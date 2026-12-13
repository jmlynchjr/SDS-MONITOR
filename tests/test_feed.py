# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.11a: Settings → Streaming. The settings, the requests Icecast and Shoutcast expect, the titles, and a
whole stream to a pretend Icecast server on this PC (real ffmpeg; skipped without it)."""
import base64
import shutil
import socket
import threading
import time
import unittest
from array import array

from support import mon


def settings(**over):
    base = {"feed/enabled": "true", "feed/host": "127.0.0.1", "feed/port": 8000, "feed/mount": "/abc",
            "feed/password": "hackme"}
    base.update(over)
    return mon.feed_config(lambda k, d=None: base.get(k, d))


class ConfigTests(unittest.TestCase):
    def test_defaults_are_broadcastify_friendly(self):
        cfg = settings()
        self.assertEqual((cfg["server"], cfg["bitrate"], cfg["samplerate"], cfg["user"]),
                         ("icecast", "16", "22050", "source"))
        self.assertTrue(cfg["enabled"] and cfg["tags"])
        self.assertEqual(mon.feed_problem(cfg), "")

    def test_bad_values_fall_back(self):
        cfg = settings(**{"feed/server": "nope", "feed/bitrate": "999", "feed/samplerate": "7",
                          "feed/port": "x", "feed/mount": "abc"})
        self.assertEqual((cfg["server"], cfg["bitrate"], cfg["samplerate"], cfg["port"], cfg["mount"]),
                         ("icecast", "16", "22050", 8000, "/abc"))

    def test_problems(self):
        self.assertIn("address", mon.feed_problem(settings(**{"feed/host": ""})))
        self.assertIn("password", mon.feed_problem(settings(**{"feed/password": ""})))
        self.assertIn("spaces", mon.feed_problem(settings(**{"feed/mount": "/a b"})))


class RequestTests(unittest.TestCase):
    def test_icecast_put(self):
        req = mon.feed_source_request(settings(**{"feed/name": "My\r\nfeed"}), "PUT").decode()
        self.assertTrue(req.startswith("PUT /abc HTTP/1.1\r\n"))
        self.assertIn("Authorization: Basic " + base64.b64encode(b"source:hackme").decode(), req)
        self.assertIn("Expect: 100-continue", req)
        self.assertIn("ice-samplerate=22050;ice-bitrate=16;ice-channels=1", req)
        self.assertIn("Ice-Name: My  feed", req)                  # no header injection
        self.assertTrue(req.endswith("\r\n\r\n"))
        self.assertTrue(mon.feed_source_request(settings(), "SOURCE").decode().startswith("SOURCE /abc HTTP/1.0"))

    def test_replies(self):
        self.assertEqual(mon.feed_reply(b"HTTP/1.1 100 Continue\r\n\r\n"), (True, "connected"))
        self.assertEqual(mon.feed_reply(b"HTTP/1.0 200 OK\r\n"), (True, "connected"))
        self.assertEqual(mon.feed_reply(b"OK2\r\nicy-caps:11\r\n"), (True, "connected"))
        self.assertIn("password", mon.feed_reply(b"HTTP/1.1 401 Authentication Required\r\n")[1])
        self.assertIn("in use", mon.feed_reply(b"HTTP/1.1 403 Forbidden\r\n")[1])
        self.assertIn("PUT", mon.feed_reply(b"HTTP/1.1 405 Method Not Allowed\r\n")[1])
        self.assertIn("password", mon.feed_reply(b"invalid password\r\n")[1])
        self.assertFalse(mon.feed_reply(b"")[0])

    def test_metadata(self):
        path, headers = mon.feed_metadata_request(settings(), "Fire - Dispatch & Ops")
        self.assertEqual(path, "/admin/metadata?mount=/abc&mode=updinfo&song=Fire%20-%20Dispatch%20%26%20Ops"
                               "&charset=UTF-8")
        self.assertTrue(headers["Authorization"].startswith("Basic "))
        path, _ = mon.feed_metadata_request(settings(**{"feed/server": "shoutcast1"}), "A B")
        self.assertEqual(path, "/admin.cgi?pass=hackme&mode=updinfo&song=A%20B")

    def test_shoutcast_headers(self):
        h = mon.feed_shoutcast_headers(settings()).decode()
        self.assertIn("icy-br:16\r\n", h)
        self.assertTrue(h.endswith("\r\n\r\n"))


class TitleTests(unittest.TestCase):
    def test_titles(self):
        info = {"System": "Palmetto 800", "Department": "Greenville Co", "Channel": "FD Dispatch",
                "Frequency": "851.0125", "Talkgroup": "1234"}
        self.assertEqual(mon.feed_tag_text(info, "{system} - {department} - {channel}"),
                         "Palmetto 800 - Greenville Co - FD Dispatch")
        self.assertEqual(mon.feed_tag_text(dict(info, Department="—"), "{system} - {department} - {channel}"),
                         "Palmetto 800 - FD Dispatch")
        self.assertEqual(mon.feed_tag_text(info, "{channel} ({talkgroup})"), "FD Dispatch (1234)")
        self.assertEqual(mon.feed_tag_text(info, "{nonsense}"), "Palmetto 800 - Greenville Co - FD Dispatch")
        self.assertEqual(mon.feed_tag_text({"Channel": "A\nB"}, "{channel}"), "A B")


class FakeIcecast:
    """Takes one source connection (PUT, answered 100 Continue) and title updates, on 127.0.0.1."""

    def __init__(self, reply=b"HTTP/1.1 100 Continue\r\n\r\n"):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self.reply, self.source_head, self.audio, self.titles = reply, b"", bytearray(), []
        self.done = threading.Event()
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        self.sock.settimeout(1)
        while not self.done.is_set():
            try:
                conn, _ = self.sock.accept()
            except OSError:
                continue
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        conn.settimeout(5)
        head = b""
        try:
            while b"\r\n\r\n" not in head:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                head += chunk
            first = head.split(b"\r\n", 1)[0]
            if first.startswith(b"GET /admin/metadata"):
                self.titles.append(first.decode())
                conn.sendall(b"HTTP/1.0 200 OK\r\n\r\n<iceresponse><return>1</return></iceresponse>")
                return
            self.source_head, rest = head.split(b"\r\n\r\n", 1)
            conn.sendall(self.reply)
            if not self.reply.split(b" ")[1].startswith((b"100", b"200")):
                return
            self.audio += rest
            while not self.done.is_set():
                chunk = conn.recv(4096)
                if not chunk:
                    break
                self.audio += chunk
        except OSError:
            pass
        finally:
            conn.close()

    def close(self):
        self.done.set()
        self.sock.close()


class StreamTests(unittest.TestCase):
    def setUp(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg isn't installed")

    def run_streamer(self, server, seconds=3.0, info=None):
        cfg = settings(**{"feed/port": server.port})
        monitor = mon.QObject()
        streamer = mon.FeedStreamer(monitor)
        statuses = []
        streamer.set_status = statuses.append
        streamer.cfg = cfg
        streamer.title = cfg["idle_text"]
        listener = mon.RemoteStreamListener(mon.FEED_INPUT_RATE)
        stop = threading.Event()
        t = threading.Thread(target=streamer.run, args=(cfg, shutil.which("ffmpeg"), stop, listener), daemon=True)
        t.start()
        tone = array("h", [4000, -4000] * 2400).tobytes()          # 0.1 s at 48 kHz
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            listener.feed("s16le", 48000, 1, tone)
            if info and len(server.audio) > 0 and time.monotonic() > end - seconds / 2:
                with streamer.title_lock:
                    streamer.title = mon.feed_tag_text(info, cfg["tag_format"])
            time.sleep(0.1)
        stop.set()
        listener.put(None)
        t.join(timeout=10)
        return statuses

    def test_streams_mp3_with_titles(self):
        server = FakeIcecast()
        self.addCleanup(server.close)
        statuses = self.run_streamer(server, seconds=4.0, info={"System": "County", "Channel": "Fire"})
        head = server.source_head.decode()
        self.assertTrue(head.startswith("PUT /abc HTTP/1.1"), head[:80])
        self.assertGreater(len(server.audio), 2000)                # about 16 kbps for a few seconds
        sync = next(i for i in range(len(server.audio) - 1)
                    if server.audio[i] == 0xFF and server.audio[i + 1] & 0xE0 == 0xE0)
        self.assertEqual((server.audio[sync + 1] >> 3) & 3, 2)    # MPEG-2 (22.05 kHz)
        titles = " ".join(server.titles)
        self.assertIn("song=Scanning", titles)
        self.assertIn("song=County%20-%20Fire", titles)
        self.assertTrue(any(s.startswith("Streaming to 127.0.0.1") for s in statuses), statuses)

    def test_wrong_password_waits_before_trying_again(self):
        server = FakeIcecast(reply=b"HTTP/1.1 401 Authentication Required\r\n\r\n")
        self.addCleanup(server.close)
        statuses = self.run_streamer(server, seconds=1.0)
        self.assertTrue(any("wrong user name or password" in s and "60 s" in s for s in statuses), statuses)
        self.assertEqual(len(server.audio), 0)

    def test_falls_back_to_source_for_old_servers(self):
        class OldIcecast(FakeIcecast):
            def handle(self, conn):
                conn.settimeout(5)
                head = conn.recv(4096)
                if head.startswith(b"GET"):
                    self.titles.append(head.split(b"\r\n", 1)[0].decode())
                    conn.close()
                    return
                if head.startswith(b"PUT"):
                    conn.sendall(b"HTTP/1.0 405 Method Not Allowed\r\n\r\n")
                    conn.close()
                    return
                self.source_head = head
                conn.sendall(b"HTTP/1.0 200 OK\r\n\r\n")
                while True:
                    try:
                        chunk = conn.recv(4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    if not chunk.startswith(b"GET"):
                        self.audio += chunk
                conn.close()
        server = OldIcecast()
        self.addCleanup(server.close)
        self.run_streamer(server, seconds=2.0)
        self.assertTrue(server.source_head.startswith(b"SOURCE /abc HTTP/1.0"), server.source_head[:40])
        self.assertGreater(len(server.audio), 500)


class SettingsPageTests(unittest.TestCase):
    def test_streaming_page_is_listed(self):
        self.assertIn(("feed", "Streaming", None), mon.SETTINGS_PAGES)


if __name__ == "__main__":
    unittest.main()
