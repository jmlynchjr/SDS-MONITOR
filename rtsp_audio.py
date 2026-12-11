#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""SDS200 network audio for SDS100 Monitor (v1.2.17): a small RTSP client that asks the way VLC does.

The SDS200 answers ffmpeg's SETUP with "400 Bad Request" over UDP and TCP alike, while VLC plays the
same stream. ffmpeg asks for "RTP/AVP/UDP;unicast;…", VLC (live555) for plain "RTP/AVP;unicast;…",
and the scanner's small RTSP server only knows the second. This client sends the plain form first
(the /UDP form, then TCP interleaved, only if that is refused), receives the RTP audio on a fixed UDP
port range, decodes it (G.711 mu-law or A-law, or L16) and writes raw 16-bit mono PCM at 8 kHz to
stdout, which is what the Monitor read from ffmpeg before. It keeps the session alive, and on SIGTERM
or SIGINT, or when the Monitor stops reading, ends it properly (TEARDOWN): the SDS200 can stop
accepting connections after one is just cut off.

Errors go to stderr worded like ffmpeg's ("Connection refused", "Server returned 400 Bad Request"),
so the Monitor's messages work for both.

Try it on its own (Ctrl+C ends it properly):
  python3 rtsp_audio.py --verbose rtsp://192.168.0.83:554/au:scanner.au > /tmp/scanner.raw
  ffmpeg -f s16le -ar 8000 -ac 1 -i /tmp/scanner.raw /tmp/scanner.wav
"""
import argparse
import os
import re
import select
import signal
import socket
import struct
import sys
import time
from urllib.parse import urlsplit

USER_AGENT = "SDS100 Monitor (rtsp_audio)"
OUT_RATE = 8000


# ---- G.711 ----------------------------------------------------------------------------
def _ulaw(b):
    b = ~b & 0xFF
    t = (((b & 0x0F) << 3) + 0x84) << ((b & 0x70) >> 4)
    return (0x84 - t) if b & 0x80 else (t - 0x84)


def _alaw(b):
    b ^= 0x55
    t = (b & 0x0F) << 4
    seg = (b & 0x70) >> 4
    if seg == 0:
        t += 8
    elif seg == 1:
        t += 0x108
    else:
        t = (t + 0x108) << (seg - 1)
    return t if b & 0x80 else -t


ULAW = [struct.pack("<h", _ulaw(i)) for i in range(256)]
ALAW = [struct.pack("<h", _alaw(i)) for i in range(256)]


def decode(payload, codec):
    if codec == "PCMU":
        return b"".join(ULAW[b] for b in payload)
    if codec == "PCMA":
        return b"".join(ALAW[b] for b in payload)
    if codec == "L16":                                   # big-endian on the wire
        n = len(payload) // 2
        return struct.pack(f"<{n}h", *struct.unpack(f">{n}h", payload[:n * 2]))
    return b""


def resample(pcm, rate, channels):
    """s16le at rate/channels → mono 8 kHz (first channel, nearest sample; scanner audio is 8 kHz)."""
    if channels > 1:
        frames = len(pcm) // (2 * channels)
        pcm = b"".join(pcm[i * 2 * channels:i * 2 * channels + 2] for i in range(frames))
    if rate == OUT_RATE or rate <= 0:
        return pcm
    n = len(pcm) // 2
    samples = struct.unpack(f"<{n}h", pcm[:n * 2])
    out = [samples[min(n - 1, int(i * rate / OUT_RATE))] for i in range(int(n * OUT_RATE / rate))]
    return struct.pack(f"<{len(out)}h", *out)


def rtp_payload(packet):
    """(payload type, payload) of an RTP packet, or None."""
    if len(packet) < 12 or packet[0] >> 6 != 2:
        return None
    cc, ext, pad = packet[0] & 0x0F, packet[0] & 0x10, packet[0] & 0x20
    pt, start = packet[1] & 0x7F, 12 + 4 * cc
    if ext:
        if len(packet) < start + 4:
            return None
        start += 4 + 4 * struct.unpack(">H", packet[start + 2:start + 4])[0]
    end = len(packet) - (packet[-1] if pad and packet else 0)
    return (pt, packet[start:end]) if start <= end else None


def media_from_sdp(sdp):
    """(control, payload type, codec, rate, channels) for the first audio stream."""
    control, pt, codec, rate, channels = "", 0, "PCMU", 8000, 1
    in_audio = False
    rtpmap = {}
    for line in sdp.splitlines():
        line = line.strip()
        if line.startswith("m="):
            if in_audio:
                break
            in_audio = line.startswith("m=audio")
            if in_audio:
                parts = line.split()
                pt = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
        elif in_audio and line.startswith("a=control:"):
            control = line[10:].strip()
        elif in_audio and line.startswith("a=rtpmap:"):
            m = re.match(r"a=rtpmap:(\d+)\s+([\w.-]+)/(\d+)(?:/(\d+))?", line)
            if m:
                rtpmap[int(m.group(1))] = (m.group(2).upper(), int(m.group(3)), int(m.group(4) or 1))
    static = {0: ("PCMU", 8000, 1), 8: ("PCMA", 8000, 1), 10: ("L16", 44100, 2), 11: ("L16", 44100, 1)}
    codec, rate, channels = rtpmap.get(pt) or static.get(pt) or (codec, rate, channels)
    return control, pt, codec, rate, channels


def track_url(base, control):
    if not control or control == "*":
        return base
    if control.startswith("rtsp://"):
        return control
    return base.rstrip("/") + "/" + control


class Failed(Exception):
    pass


class Session:
    def __init__(self, url, first_port, last_port, verbose=False, timeout=8.0):
        self.url, self.first_port, self.last_port = url, first_port, last_port
        self.verbose, self.timeout = verbose, timeout
        self.cseq = 0
        self.session = None
        self.keepalive = 55.0
        self.sock = None
        self.rtp = self.rtcp = None
        self.interleaved = False
        self.buffer = b""
        self.options_ok = "OPTIONS"

    def log(self, text):
        if self.verbose:
            sys.stderr.write(text.rstrip() + "\n")
            sys.stderr.flush()

    # ---- RTSP ---------------------------------------------------------------------
    def connect(self):
        parts = urlsplit(self.url)
        host, port = parts.hostname, parts.port or 554
        if not host:
            raise Failed(f"{self.url}: not an rtsp:// address")
        try:
            self.sock = socket.create_connection((host, port), timeout=self.timeout)
        except ConnectionRefusedError:
            raise Failed("Error opening input files: Connection refused") from None
        except socket.timeout:
            raise Failed("Error opening input files: Connection timed out") from None
        except OSError as exc:
            raise Failed(f"Error opening input files: {exc.strerror or exc}") from None
        self.sock.settimeout(self.timeout)
        self.host = host

    def request(self, method, url, headers=()):
        self.cseq += 1
        lines = [f"{method} {url} RTSP/1.0", f"CSeq: {self.cseq}", f"User-Agent: {USER_AGENT}"]
        lines += list(headers)
        if self.session and method != "DESCRIBE":
            lines.append(f"Session: {self.session}")
        text = "\r\n".join(lines) + "\r\n\r\n"
        self.log(">> " + text.replace("\r\n", "\n>> ").rstrip("> \n"))
        self.sock.sendall(text.encode())
        return self.response()

    def response(self):
        while True:
            # Interleaved RTP may come before the reply on a TCP session.
            while self.buffer[:1] == b"$" and len(self.buffer) >= 4:
                size = struct.unpack(">H", self.buffer[2:4])[0]
                if len(self.buffer) < 4 + size:
                    break
                self.buffer = self.buffer[4 + size:]
            if b"\r\n\r\n" in self.buffer and self.buffer[:1] != b"$":
                head, _, rest = self.buffer.partition(b"\r\n\r\n")
                lines = head.decode("utf-8", "replace").split("\r\n")
                headers = {}
                for line in lines[1:]:
                    key, _, value = line.partition(":")
                    headers[key.strip().lower()] = value.strip()
                length = int(headers.get("content-length", "0") or 0)
                if len(rest) >= length:
                    body, self.buffer = rest[:length].decode("utf-8", "replace"), rest[length:]
                    self.log("<< " + "\n<< ".join(lines) + ("\n<< " + body.replace("\n", "\n<< ") if body else ""))
                    status = lines[0].split(" ", 2)
                    code = int(status[1]) if len(status) > 1 and status[1].isdigit() else 0
                    return code, (status[2] if len(status) > 2 else ""), headers, body
            try:
                data = self.sock.recv(65536)
            except socket.timeout:
                raise Failed("Error opening input files: Connection timed out (no answer from the scanner)") from None
            if not data:
                raise Failed("Error opening input files: the scanner closed the connection")
            self.buffer += data

    @staticmethod
    def check(code, reason):
        if code != 200:
            raise Failed(f"Error opening input files: Server returned {code} {reason}".rstrip())

    def bind_ports(self):
        for port in range(self.first_port - self.first_port % 2, self.last_port, 2):
            if port < self.first_port:
                continue
            a = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            b = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                a.bind(("0.0.0.0", port))
                b.bind(("0.0.0.0", port + 1))
            except OSError:
                a.close()
                b.close()
                continue
            a.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
            self.rtp, self.rtcp = a, b
            return port
        raise Failed(f"Error opening input files: no free UDP port between {self.first_port} and {self.last_port}")

    def open(self):
        self.connect()
        code, reason, headers, _ = self.request("OPTIONS", self.url)
        if code == 200:
            self.options_ok = "GET_PARAMETER" if "GET_PARAMETER" in headers.get("public", "").upper() else "OPTIONS"
        code, reason, headers, sdp = self.request("DESCRIBE", self.url, ["Accept: application/sdp"])
        self.check(code, reason)
        base = headers.get("content-base") or headers.get("content-location") or self.url
        control, self.pt, self.codec, self.rate, self.channels = media_from_sdp(sdp)
        if self.codec not in ("PCMU", "PCMA", "L16"):
            raise Failed(f"Error opening input files: the stream's audio ({self.codec}) isn't one this client knows")
        target = track_url(base, control)
        port = self.bind_ports()
        tries = [f"RTP/AVP;unicast;client_port={port}-{port + 1}",          # what VLC sends
                 f"RTP/AVP/UDP;unicast;client_port={port}-{port + 1}",      # what ffmpeg sends
                 "RTP/AVP/TCP;unicast;interleaved=0-1"]
        last = (0, "")
        for transport in tries:
            code, reason, headers, _ = self.request("SETUP", target, [f"Transport: {transport}"])
            if code == 200:
                self.interleaved = "interleaved" in headers.get("transport", transport).lower()
                break
            last = (code, reason)
            if code not in (400, 461):
                break
        else:
            code = 0
        if code != 200:
            self.check(*last)
        session = headers.get("session", "")
        self.session = session.split(";")[0].strip() or None
        m = re.search(r"timeout=(\d+)", session)
        if m:
            self.keepalive = max(5.0, int(m.group(1)) * 0.5)
        code, reason, _, _ = self.request("PLAY", base, ["Range: npt=0.000-"])
        self.check(code, reason)

    def teardown(self):
        if self.sock is None:
            return
        try:
            if self.session:
                self.sock.settimeout(2.0)
                self.request("TEARDOWN", self.url)
        except Exception as exc:                          # leaving anyway
            self.log(f"(TEARDOWN: {exc})")
        for s in (self.sock, self.rtp, self.rtcp):
            try:
                if s is not None:
                    s.close()
            except OSError:
                pass
        self.sock = None


def run(args):
    stop = {"now": False}

    def ask_stop(*_a):
        stop["now"] = True
    signal.signal(signal.SIGTERM, ask_stop)
    signal.signal(signal.SIGINT, ask_stop)
    try:
        signal.signal(signal.SIGPIPE, signal.SIG_IGN)     # a closed pipe raises instead, ending properly
    except (AttributeError, ValueError):
        pass
    s = Session(args.url, args.min_port, args.max_port, args.verbose)
    out = sys.stdout.buffer
    code = 0
    try:
        s.open()
        s.log(f"Playing: {s.codec} {s.rate} Hz {s.channels} ch, "
              + ("TCP interleaved" if s.interleaved else f"UDP port {s.rtp.getsockname()[1]}"))
        last_alive = time.monotonic()
        s.sock.settimeout(None)
        while not stop["now"]:
            watch = [s.sock] + ([] if s.interleaved else [s.rtp, s.rtcp])
            try:
                ready, _, _ = select.select(watch, [], [], 0.5)
            except InterruptedError:
                continue
            for sock in ready:
                if sock is s.rtcp:
                    s.rtcp.recv(2048)                       # sender reports: not needed
                    continue
                if sock is s.rtp:
                    packets = [s.rtp.recv(65536)]
                else:
                    data = s.sock.recv(65536)
                    if not data:
                        raise Failed("the scanner closed the connection")
                    s.buffer += data
                    packets = []
                    while s.buffer[:1] == b"$" and len(s.buffer) >= 4:
                        size = struct.unpack(">H", s.buffer[2:4])[0]
                        if len(s.buffer) < 4 + size:
                            break
                        if s.buffer[1] == 0:
                            packets.append(s.buffer[4:4 + size])
                        s.buffer = s.buffer[4 + size:]
                    if s.buffer and s.buffer[:1] != b"$" and b"\r\n\r\n" in s.buffer:
                        head, _, s.buffer = s.buffer.partition(b"\r\n\r\n")   # a keep-alive reply
                        s.log("<< " + head.decode("utf-8", "replace").replace("\r\n", "\n<< "))
                pcm = b""
                for packet in packets:
                    got = rtp_payload(packet)
                    if got is None:
                        continue
                    pt, payload = got
                    if pt == s.pt or (pt in (0, 8) and s.codec in ("PCMU", "PCMA")):
                        codec = {0: "PCMU", 8: "PCMA"}.get(pt, s.codec)
                        pcm += resample(decode(payload, codec), s.rate, s.channels)
                if pcm:
                    try:
                        out.write(pcm)
                        out.flush()
                    except (BrokenPipeError, OSError):
                        stop["now"] = True                  # the Monitor stopped reading
            if time.monotonic() - last_alive > s.keepalive:
                last_alive = time.monotonic()
                s.cseq += 1
                text = (f"{s.options_ok} {s.url} RTSP/1.0\r\nCSeq: {s.cseq}\r\nUser-Agent: {USER_AGENT}\r\n"
                        + (f"Session: {s.session}\r\n" if s.session else "") + "\r\n")
                s.log(">> keep-alive " + s.options_ok)
                s.sock.sendall(text.encode())
    except Failed as exc:
        sys.stderr.write(f"{exc}\n")
        code = 1
    except OSError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        code = 1
    finally:
        s.teardown()
    return code


def main(argv=None):
    p = argparse.ArgumentParser(description="Receive an SDS200's RTSP audio as raw s16le mono 8 kHz on stdout.")
    p.add_argument("url")
    p.add_argument("--min-port", type=int, default=50000)
    p.add_argument("--max-port", type=int, default=50009)
    p.add_argument("--verbose", "-v", action="store_true", help="show the RTSP conversation on stderr")
    args = p.parse_args(argv)
    if os.isatty(1):
        sys.stderr.write("(writing raw audio to the terminal; redirect it to a file, e.g. > /tmp/scanner.raw)\n")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
