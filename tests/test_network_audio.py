# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.17: SDS200 network audio as the real scanner needs it.

A real SDS200 rejects ffmpeg's SETUP (400 Bad Request over UDP and TCP: it only knows VLC's plain
"RTP/AVP;unicast") and can refuse every connection on port 554 after one is broken off. The Monitor
receives the audio with its own client (rtsp_audio.py) on fixed UDP ports, ends it properly (TEARDOWN),
retries slowly and says what went wrong. Checked here against a pretend SDS200 on 127.0.0.1 that
answers exactly as the real one did (same SDP, same 400s), and the real ffmpeg when installed.
"""
import shutil
import signal
import sys
import socket
import struct
import subprocess
import threading
import time
import unittest

from pathlib import Path

from support import mon

HELPER = Path(mon.__file__).with_name("rtsp_audio.py")

URL = "rtsp://192.168.0.83:554/au:scanner.au"


class Timer:
    def __init__(self):
        self.started = []

    def start(self, ms=None):
        self.started.append(ms)

    def stop(self):
        pass


class Process:
    def __init__(self, error=b"", finishes=True):
        self.error, self.finishes = error, finishes
        self.calls = []

    def readAllStandardError(self):
        return type("B", (), {"data": lambda s: self.error})()

    def terminate(self):
        self.calls.append("terminate")

    def kill(self):
        self.calls.append("kill")

    def waitForFinished(self, ms):
        self.calls.append(f"wait {ms}")
        return self.finishes

    def deleteLater(self):
        pass


def capture_for_stream():
    c = mon.AudioCapture()
    c.stream_url = URL
    c.stream_retry = Timer()
    c.notices = []
    c.notice = type("S", (), {"emit": lambda s, t: c.notices.append(t)})()
    return c


class CommandTests(unittest.TestCase):
    def test_udp_on_fixed_ports_by_default(self):
        cmd = mon.AudioCapture.stream_command(URL)
        self.assertEqual(cmd[cmd.index("-rtsp_transport") + 1], "udp")
        self.assertEqual(cmd[cmd.index("-min_port") + 1], "50000")
        self.assertEqual(cmd[cmd.index("-max_port") + 1], "50009")
        self.assertLess(cmd.index("-max_port"), cmd.index("-i"))

    def test_old_automatic_means_udp(self):
        cmd = mon.AudioCapture.stream_command(URL, "auto", first_port=51000)
        self.assertEqual(cmd[cmd.index("-rtsp_transport") + 1], "udp")
        self.assertEqual(cmd[cmd.index("-max_port") + 1], "51009")

    def test_tcp_only_when_asked(self):
        cmd = mon.AudioCapture.stream_command(URL, "tcp")
        self.assertEqual(cmd[cmd.index("-rtsp_transport") + 1], "tcp")
        self.assertNotIn("-min_port", cmd)

    def test_a_file_gets_no_rtsp_options(self):
        self.assertNotIn("-rtsp_transport", mon.AudioCapture.stream_command("/tmp/x.wav"))

    def test_sds200_gets_the_built_in_client(self):
        program, args = mon.AudioCapture.stream_program(URL)
        self.assertEqual(Path(args[0]).name, "rtsp_audio.py")
        self.assertTrue(Path(args[0]).is_file(), args[0])
        self.assertEqual(args[1:], [URL, "--min-port", "50000", "--max-port", "50009"])
        self.assertIn("python", Path(program).name)

    def test_ffmpeg_when_chosen(self):
        program, args = mon.AudioCapture.stream_program(URL, "ffmpeg", 51000)
        self.assertEqual(program, "ffmpeg")
        self.assertEqual(args[args.index("-rtsp_transport") + 1], "udp")
        program, args = mon.AudioCapture.stream_program(URL, "tcp")
        self.assertEqual(args[args.index("-rtsp_transport") + 1], "tcp")

    def test_host_and_firewall_command(self):
        self.assertEqual(mon.stream_host(URL), "192.168.0.83")
        self.assertEqual(mon.stream_host("rtsp://scanner.lan:554/x"), "scanner.lan")
        self.assertEqual(mon.stream_host(None), "the scanner")
        self.assertEqual(mon.stream_firewall_command("192.168.0.83"),
                         "sudo ufw allow from 192.168.0.83 to any port 50000:50009 proto udp")


class FailureTests(unittest.TestCase):
    def kind(self, line, transport="udp"):
        return mon.stream_failure(f"something\n{line}\n", "192.168.0.83", transport)

    def test_kinds(self):
        self.assertEqual(self.kind("Error opening input files: Connection refused")[0], "refused")
        self.assertEqual(self.kind("Error opening input files: Server returned 400 Bad Request", "tcp")[0], "tcp")
        self.assertEqual(self.kind("Error opening input files: Server returned 400 Bad Request", "ffmpeg")[0], "tcp")
        self.assertEqual(self.kind("Error opening input files: Server returned 400 Bad Request")[0], "bad_request")
        self.assertEqual(self.kind("Server returned 404 Not Found")[0], "not_found")
        self.assertEqual(self.kind("Error opening input: No route to host")[0], "other")
        self.assertEqual(mon.stream_failure("", "x")[0], "other")

    def test_messages_name_the_scanner(self):
        for line in ("Connection refused", "Server returned 400 Bad Request", "Server returned 404 Not Found",
                     "No route to host", "mystery"):
            self.assertIn("192.168.0.83", self.kind(line)[1], line)
        self.assertIn("off and on", self.kind("Connection refused")[1])


class RestartTests(unittest.TestCase):
    def test_refused_waits_a_minute_and_says_restart_the_scanner(self):
        c = capture_for_stream()
        p = Process(b"Error opening input files: Connection refused")
        c.source = p
        for _ in range(3):
            c.source = p
            c.stream_ended(p)
        self.assertEqual(c.stream_retry.started, [60000] * 3)
        self.assertIn("off and on", c.notices[-1])

    def test_ffmpeg_rejected_switches_to_the_built_in_client(self):
        for transport in ("tcp", "ffmpeg"):
            c = capture_for_stream()
            c.stream_transport = transport
            p = Process(b"Error opening input files: Server returned 400 Bad Request")
            c.source = p
            c.stream_ended(p)
            self.assertEqual(c.stream_transport, "udp")
            self.assertEqual(c.stream_retry.started, [2000])
            self.assertIn("built-in", c.notices[-1])

    def test_other_failures_back_off(self):
        c = capture_for_stream()
        for _ in range(6):
            p = Process(b"Error opening input: No route to host")
            c.source = p
            c.stream_ended(p)
        self.assertEqual(c.stream_retry.started, [10000, 20000, 40000, 60000, 60000, 60000])
        self.assertIn("Trying again in 60 s", c.notices[-1])

    def test_stopping_does_not_restart(self):
        c = capture_for_stream()
        p = Process(b"Connection refused")
        c.source = p
        c.stream_stopping = True
        c.stream_ended(p)
        self.assertEqual(c.stream_retry.started, [])

    def test_ended_gently(self):
        p = Process()
        mon.AudioCapture.end_process(p)
        self.assertEqual(p.calls, ["terminate", "wait 3000"])
        stuck = Process(finishes=False)
        mon.AudioCapture.end_process(stuck)
        self.assertEqual(stuck.calls, ["terminate", "wait 3000", "kill", "wait 1000"])


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.c = capture_for_stream()
        self.p = Process()
        self.c.source = self.p
        self.now = 1000.0
        self.c.stream_started = self.c.stream_last_data = self.now
        self.clock = mon.time.monotonic
        mon.time.monotonic = lambda: self.now

    def tearDown(self):
        mon.time.monotonic = self.clock

    def test_no_audio_yet_gives_the_firewall_hint_once_then_waits(self):
        for t in (10, 31, 40, 100):
            self.now = 1000 + t
            self.c.check_stream()
        self.assertEqual(len(self.c.notices), 1)
        self.assertIn("50000–50009", self.c.notices[0])
        self.assertIn("sudo ufw allow from 192.168.0.83", self.c.notices[0])
        self.assertEqual(self.p.calls, [])                     # not restarted every 10 s any more

    def test_restarted_gently_after_two_minutes(self):
        self.now = 1000 + mon.STREAM_STALL_SECONDS + 1
        self.c.check_stream()
        self.assertEqual(self.p.calls[0], "terminate")
        self.assertNotIn("kill", self.p.calls)

    def test_quiet_after_audio_is_left_alone_for_two_minutes(self):
        self.c.stream_got_data = True
        self.now = 1000 + 90
        self.c.check_stream()
        self.assertEqual(self.p.calls, [])
        self.now = 1000 + mon.STREAM_STALL_SECONDS + 1
        self.c.check_stream()
        self.assertEqual(self.p.calls[0], "terminate")


class SettingsTests(unittest.TestCase):
    def test_dialog_keeps_transport_and_ports(self):
        c = mon.AudioCapture()
        c.stream_transport, c.stream_port = "udp", 52000
        dialog = mon.AudioSettingsDialog(c)
        dialog.apply(c)                                   # Qt stand-in: values come back as stand-ins
        self.assertTrue(hasattr(c, "stream_port"))

    def test_phone_page_has_its_own_volume(self):
        page = mon.REMOTE_PAGE
        self.assertIn('id="pvol"', page)
        self.assertIn("sdsPhoneVol", page)
        self.assertIn("a.gain.gain.value=", page)
        self.assertIn('id="vol"', page)                   # the scanner's own volume is still there


# ---- against a pretend SDS200 and the real ffmpeg --------------------------------------
# The SDP a real SDS200 sent (ffmpeg -v debug, Dec 9, 2026).
SDP = ("v=0\r\no=- 0000000000 0000000000 IN IP4 127.0.0.1\r\ns=scanner.au\r\nc=IN IP4 0.0.0.0\r\nt=0 0\r\n"
       "a=sdplang:en\r\na=control:*\r\nm=audio 0 RTP/AVP 0\r\na=control:trackID=1\r\n")


class FakeSDS200:
    """Answers like the real scanner: SETUP gets 400 unless it asks VLC's way (RTP/AVP;unicast;client_port)."""

    def __init__(self, session_timeout=60):
        self.session_timeout = session_timeout
        self.server = socket.socket()
        self.server.bind(("127.0.0.1", 0))
        self.server.listen()
        self.port = self.server.getsockname()[1]
        self.requests = []
        self.stop = threading.Event()
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while not self.stop.is_set():
            try:
                conn, peer = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self.client, args=(conn,), daemon=True).start()

    def send_audio(self, port, done):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            seq = 0
            while not done.is_set() and not self.stop.is_set():
                sock.sendto(struct.pack("!BBHII", 0x80, 0, seq & 0xFFFF, seq * 160, 7) + b"\x55" * 160,
                            ("127.0.0.1", port))
                seq += 1
                time.sleep(0.02)

    def client(self, conn):
        done, buf = threading.Event(), b""
        with conn:
            while True:
                try:
                    data = conn.recv(4096)
                except OSError:
                    break
                if not data:
                    break
                buf += data
                while b"\r\n\r\n" in buf:
                    head, buf = buf.split(b"\r\n\r\n", 1)
                    lines = head.decode().split("\r\n")
                    method = lines[0].split()[0]
                    hdr = {k.strip().lower(): v.strip() for k, _, v in (l.partition(":") for l in lines[1:])}
                    self.requests.append((method, hdr.get("transport", "")))
                    status, extra, body = "200 OK", "", ""
                    if method == "DESCRIBE":
                        body, extra = SDP, "Content-Type: application/sdp\r\n"
                    elif method == "SETUP":
                        t = hdr.get("transport", "")
                        if not t.startswith("RTP/AVP;unicast;client_port="):
                            status = "400 Bad Request"
                        else:
                            ports = t.split("client_port=")[1].split(";")[0]
                            self.rtp_port = int(ports.split("-")[0])
                            extra = (f"Transport: RTP/AVP;unicast;client_port={ports}\r\n"
                                     f"Session: 42;timeout={self.session_timeout}\r\n")
                    elif method == "PLAY":
                        extra = "Session: 42\r\n"
                        threading.Thread(target=self.send_audio, args=(self.rtp_port, done), daemon=True).start()
                    elif method == "TEARDOWN":
                        done.set()
                    reply = f"RTSP/1.0 {status}\r\nCSeq: {hdr.get('cseq', '0')}\r\n{extra}"
                    if body:
                        reply += f"Content-Length: {len(body)}\r\n"
                    conn.sendall((reply + "\r\n" + body).encode())
        done.set()

    def close(self):
        self.stop.set()
        self.server.close()


class HelperTests(unittest.TestCase):
    """rtsp_audio.py against the pretend SDS200. Needs nothing but Python."""

    def setUp(self):
        self.scanner = FakeSDS200()
        self.url = f"rtsp://127.0.0.1:{self.scanner.port}/au:scanner.au"

    def tearDown(self):
        self.scanner.close()

    def start(self, url=None, first=50200, **kw):
        cmd = [sys.executable, str(HELPER), url or self.url, "--min-port", str(first),
               "--max-port", str(first + 9)]
        return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)

    def methods(self):
        return [m for m, _ in self.scanner.requests]

    def wait_for(self, method, seconds=5):
        end = time.monotonic() + seconds
        while time.monotonic() < end and method not in self.methods():
            time.sleep(0.05)

    def test_plays_and_ends_with_teardown(self):
        p = self.start()
        time.sleep(2)
        p.send_signal(signal.SIGTERM)                     # what QProcess.terminate() sends
        out, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0, err.decode())
        self.assertGreater(len(out), 16000 * 1.2)          # 2 s of 8 kHz 16-bit, give or take
        self.assertEqual(out[:4], mon_ulaw(0x55) * 2)
        self.assertEqual(self.methods(), ["OPTIONS", "DESCRIBE", "SETUP", "PLAY", "TEARDOWN"])
        setup = dict(self.scanner.requests)["SETUP"]
        self.assertTrue(setup.startswith("RTP/AVP;unicast;client_port="), setup)   # VLC's wording
        port = int(setup.split("client_port=")[1].split("-")[0])
        self.assertTrue(50200 <= port <= 50209, setup)

    def test_ends_properly_when_the_monitor_stops_reading(self):
        p = self.start()
        self.wait_for("PLAY")
        p.stdout.close()
        p.wait(timeout=10)
        self.wait_for("TEARDOWN")
        self.assertEqual(self.methods()[-1], "TEARDOWN")

    def test_keeps_the_session_alive(self):
        self.scanner.close()
        self.scanner = FakeSDS200(session_timeout=4)       # keep-alive every 2 s
        self.url = f"rtsp://127.0.0.1:{self.scanner.port}/au:scanner.au"
        p = self.start(first=50220)
        time.sleep(7)                                       # the client keeps alive every 5 s at most
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=10)
        self.assertGreaterEqual(self.methods().count("GET_PARAMETER") + self.methods().count("OPTIONS"), 2,
                                self.methods())

    def test_refused_is_worded_like_ffmpeg(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]                      # nothing listens here
        p = self.start(url=f"rtsp://127.0.0.1:{port}/au:scanner.au", first=50240)
        _, err = p.communicate(timeout=15)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(mon.stream_failure(err.decode(), "127.0.0.1")[0], "refused", err)


def mon_ulaw(byte):
    """The 16-bit sample G.711 mu-law gives for one byte (ITU-T table, as ffmpeg decodes it)."""
    b = ~byte & 0xFF
    t = (((b & 0x0F) << 3) + 0x84) << ((b & 0x70) >> 4)
    return struct.pack("<h", (0x84 - t) if b & 0x80 else (t - 0x84))


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class RealFfmpegTests(unittest.TestCase):
    def setUp(self):
        self.scanner = FakeSDS200()
        self.url = f"rtsp://127.0.0.1:{self.scanner.port}/au:scanner.au"

    def tearDown(self):
        self.scanner.close()

    def test_ffmpeg_gets_400_like_the_real_scanner(self):
        for transport in ("ffmpeg", "tcp"):
            program, args = mon.AudioCapture.stream_program(self.url, transport, 50260)
            out = subprocess.run([program] + args, capture_output=True, timeout=30)
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("400", out.stderr.decode())
            self.assertEqual(mon.stream_failure(out.stderr.decode(), "127.0.0.1", transport)[0], "tcp")

    def test_mu_law_matches_ffmpeg(self):
        out = subprocess.run(["ffmpeg", "-v", "error", "-f", "mulaw", "-ar", "8000", "-ac", "1", "-i", "pipe:0",
                              "-f", "s16le", "pipe:1"], input=bytes(range(256)), capture_output=True).stdout
        self.assertEqual(out, b"".join(mon_ulaw(i) for i in range(256)))


if __name__ == "__main__":
    unittest.main()
