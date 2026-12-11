# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.19: phone remote audio that keeps playing with the phone locked — an MP3 stream for an <audio> player."""
import json
import queue
import shutil
import threading
import time
import unittest
import urllib.error
import urllib.request
from array import array

from support import mon, monitor


class FakeClock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class ResamplerTests(unittest.TestCase):
    def test_same_rate_passes_through(self):
        r = mon.LinearResampler(16000, 16000)
        self.assertEqual(list(r.convert(array("h", [1, 2, 3]))), [1, 2, 3])

    def test_doubling_interpolates_across_pieces(self):
        r = mon.LinearResampler(8000, 16000)
        out = list(r.convert(array("h", [0, 100]))) + list(r.convert(array("h", [200, 300])))
        self.assertEqual(out, [0, 50, 100, 150, 200, 250])

    def test_odd_rates_keep_time(self):
        r = mon.LinearResampler(14700, 16000)
        total = sum(len(r.convert(array("h", [5] * 147))) for _ in range(100))   # one second
        self.assertLessEqual(abs(total - 16000), 2)


class StreamListenerTests(unittest.TestCase):
    def test_48k_stereo_becomes_16k_mono(self):
        li = mon.RemoteStreamListener(16000, sid="abc")
        li.feed("s16le", 48000, 2, array("h", [300, -5] * 48).tobytes())
        kind, pcm = li.chunks.get_nowait()
        self.assertEqual(kind, "pcm")
        self.assertTrue(all(v == 300 for v in pcm))
        self.assertIn(len(pcm), (15, 16))
        li.feed("s16le", 0, 1, b"\0\0")              # no rate known: ignored
        self.assertTrue(li.chunks.empty())

    def test_rates_that_dont_divide_come_out_exact(self):
        li = mon.RemoteStreamListener(16000)
        got = 0
        for _ in range(100):
            li.feed("s16le", 44100, 1, array("h", [7] * 441).tobytes())
            while not li.chunks.empty():
                got += len(li.chunks.get_nowait()[1])
        self.assertLessEqual(abs(got - 16000), 4)


class PaceTests(unittest.TestCase):
    def run_pace(self, steps, rate=1000):
        """Runs remote_pace with a fake clock; `steps` is a list of (seconds to advance, samples to add)."""
        li = mon.RemoteStreamListener(rate)
        clock, written, stop = FakeClock(), [], threading.Event()
        plan = list(steps)

        def sleep(_):
            if not plan:
                stop.set()
                return
            dt, samples = plan.pop(0)
            if samples is not None:
                li.chunks.put(("pcm", array("h", samples)))
            clock.t += dt

        def write(b):
            a = array("h")
            a.frombytes(b)
            written.append(a)
        mon.remote_pace(li, write, rate, stop, clock=clock, sleep=sleep)
        return li, written

    def test_real_time_with_silence_while_quiet(self):
        _, w = self.run_pace([(0.1, None)] * 10)                  # one second, nothing arriving
        self.assertEqual(len(w[0]), 250)                           # the quarter second to start with
        self.assertLessEqual(abs(sum(len(a) for a in w[1:]) - 1000), 1)
        self.assertFalse(any(v for a in w for v in a))

    def test_audio_waits_for_a_quarter_second_then_plays_in_order(self):
        steps = [(0.1, list(range(1, 101))), (0.1, list(range(101, 201))), (0.1, list(range(201, 301))),
                 (0.1, list(range(301, 401))), (0.1, None), (0.1, None)]
        _, w = self.run_pace(steps)
        out = [v for a in w[1:] for v in a]
        played = [v for v in out if v]
        self.assertEqual(played, list(range(1, len(played) + 1)))  # nothing lost or reordered
        self.assertGreater(len(played), 250)

    def test_backlog_is_cut_to_the_newest(self):
        burst = list(range(1, 3001))                               # 3 s arrives at once
        _, w = self.run_pace([(0.1, burst), (0.1, None)])
        out = [v for a in w[1:] for v in a if v]
        self.assertTrue(out)
        self.assertGreater(out[0], 2000)                           # the old part was dropped

    def test_gain_and_stop(self):
        li = mon.RemoteStreamListener(1000)
        li.gain = 2.0
        self.assertEqual(list(mon.remote_apply_gain(array("h", [100, 20000, -20000]), 2.0)), [200, 32767, -32768])
        li.put(None)
        stop = threading.Event()
        mon.remote_pace(li, lambda b: None, 1000, stop, clock=FakeClock(), sleep=lambda _: None)
        self.assertTrue(stop.is_set())

    def test_mp3_command(self):
        cmd = mon.remote_mp3_command(16000, "48k", "/usr/bin/ffmpeg")
        self.assertEqual(cmd[0], "/usr/bin/ffmpeg")
        for part in ("libmp3lame", "48k", "32000", "pipe:0", "pipe:1"):
            self.assertIn(part, cmd)
        self.assertEqual(set(mon.REMOTE_STREAM_BITRATES), set(mon.REMOTE_AUDIO_RATES))


class StreamServerTests(unittest.TestCase):
    def setUp(self):
        self.m = m = monitor(fresh=True)
        m.settings["remote/enabled"] = "true"
        m.settings["remote/port"] = 0
        self.srv = srv = m.remote
        srv.shutdown()
        srv.start()
        self.addCleanup(srv.shutdown)
        self.assertTrue(srv.running, srv.error)
        self.port = srv.httpd.server_address[1]

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def post(self, path, body, key=None):
        req = urllib.request.Request(self.url(path), method="POST", data=json.dumps(body).encode(),
                                     headers={"X-Key": self.srv.key if key is None else key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())

    def test_ticket_needs_the_key_and_new_key_cancels_it(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post("/api/stream_ticket", {}, key="0" * 32)
        self.assertEqual(cm.exception.code, 401)
        t = self.post("/api/stream_ticket", {})["ticket"]
        self.assertEqual(len(t), 32)
        self.assertNotEqual(t, self.srv.key)
        self.assertTrue(self.srv.ticket_ok(t))
        self.srv.new_key()
        self.assertFalse(self.srv.ticket_ok(t))

    def test_stream_refuses_a_wrong_ticket(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(self.url("/api/live.mp3?t=" + "a" * 32), timeout=5)
        self.assertEqual(cm.exception.code, 401)
        self.m.settings["remote/audio"] = "false"
        t = self.srv.issue_ticket()
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(self.url("/api/live.mp3?t=" + t), timeout=5)
        self.assertEqual(cm.exception.code, 403)

    def test_state_says_whether_the_stream_can_run(self):
        self.srv.refresh()
        self.srv.asked = time.monotonic()
        self.srv.refresh()
        self.assertEqual(self.srv.snapshot()["audio"]["lock_stream"], bool(shutil.which("ffmpeg")))

    def test_mp3_stream_plays_and_phone_vol_reaches_it(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg isn't installed")
        t = self.srv.issue_ticket()
        r = urllib.request.urlopen(self.url(f"/api/live.mp3?t={t}&sid=phone1&rate=16000&v=150"), timeout=10)
        self.assertEqual(r.headers["Content-Type"], "audio/mpeg")
        for _ in range(100):
            if self.srv.listeners:
                break
            time.sleep(0.02)
        li = self.srv.listeners[0]
        self.assertIsInstance(li, mon.RemoteStreamListener)
        self.assertAlmostEqual(li.gain, 1.5)
        cap = type("Cap", (), {"fmt_name": "s16le", "rate": 48000, "channels": 1})()
        for _ in range(10):
            self.srv.audio_tap(cap, array("h", [3000, -3000] * 2400).tobytes())
        data = r.read(4096)
        sync = next(i for i in range(len(data) - 1) if data[i] == 0xFF and data[i + 1] & 0xE0 == 0xE0)
        self.assertEqual(data[sync + 1] & 0x18, 0x18)              # MPEG-1
        self.assertEqual((data[sync + 1] >> 1) & 3, 1)             # Layer III
        self.assertTrue(self.post("/api/stream_vol", {"sid": "phone1", "value": 50})["ok"])
        self.assertAlmostEqual(li.gain, 0.5)
        self.assertFalse(self.post("/api/stream_vol", {"sid": "other", "value": 50})["ok"])
        with self.assertRaises(urllib.error.HTTPError):
            self.post("/api/stream_vol", {"sid": "phone1", "value": 500})
        r.close()
        self.srv.shutdown()
        for _ in range(150):
            if not self.srv.listeners:
                break
            time.sleep(0.02)
        self.assertEqual(self.srv.listeners, [])


class PageTests(unittest.TestCase):
    def test_page_has_the_lock_screen_player(self):
        page = mon.REMOTE_PAGE
        for part in ('<audio id="player"', "playsinline", 'id="lmode"', "/api/stream_ticket", "/api/live.mp3",
                     "mediaSession", "/api/stream_vol", "Keeps playing when locked"):
            self.assertIn(part, page)


if __name__ == "__main__":
    unittest.main()
