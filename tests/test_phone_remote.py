# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.1: the phone remote — who may connect, pairing, the controls, the screen, quick keys and the audio stream."""
import json
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from array import array
from pathlib import Path

from support import mon, monitor


class Recorder:
    def __init__(self, result=None):
        self.calls, self.result = [], result

    def __call__(self, *args):
        self.calls.append(args if len(args) != 1 else args[0])
        return self.result


class AddressTests(unittest.TestCase):
    def test_home_network_vpn_and_this_pc_are_allowed(self):
        for addr in ("127.0.0.1", "192.168.1.23", "10.4.5.6", "172.20.0.9", "100.101.102.103", "::1",
                     "fd7a:115c:a1e0::1", "fe80::1%wlan0", "::ffff:192.168.1.5"):
            self.assertTrue(mon.remote_client_allowed(addr), addr)

    def test_internet_addresses_are_refused_unless_allowed(self):
        for addr in ("8.8.8.8", "2001:4860:4860::8888", "::ffff:8.8.8.8", "100.128.0.1", "nonsense"):
            self.assertFalse(mon.remote_client_allowed(addr), addr)
        self.assertTrue(mon.remote_client_allowed("8.8.8.8", any_address=True))

    def test_url_puts_the_key_in_the_fragment(self):
        self.assertEqual(mon.remote_url("192.168.1.5", 8460, "ab" * 16), "http://192.168.1.5:8460/#k=" + "ab" * 16)
        self.assertEqual(mon.remote_url("fd7a::1", 8460), "http://[fd7a::1]:8460/")


class QrTests(unittest.TestCase):
    def test_size_and_finder_patterns(self):
        for text, size in (("x", 21), ("http://192.168.1.50:8460/#k=" + "a" * 32, 33), ("b" * 200, 57)):
            m = mon.qr_matrix(text)
            self.assertEqual((len(m), len(m[0])), (size, size))
            for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
                self.assertTrue(m[cy][cx])                       # finder centre
                self.assertFalse(m[cy][cx + 2])                  # its white ring
                self.assertTrue(m[cy + 3][cx])                   # its dark border
            self.assertTrue(m[size - 8][8])                      # the dark module

    def test_too_long_is_refused(self):
        with self.assertRaises(ValueError):
            mon.qr_matrix("z" * 500)

    def test_a_phone_camera_can_read_it(self):
        try:
            import cv2
            import numpy as np
            detector = cv2.QRCodeDetectorAruco()
        except (ImportError, AttributeError):
            self.skipTest("OpenCV isn't installed")
        for text in ("http://192.168.1.50:8460/#k=" + "0123456789abcdef" * 2,
                     "http://100.64.12.200:8460/#k=" + "f" * 32, "http://[fd7a:115c:a1e0::9]:65535/#k=" + "1" * 32):
            m = mon.qr_matrix(text)
            n, s = len(m), 8
            img = np.full(((n + 8) * s, (n + 8) * s), 255, np.uint8)
            for y, row in enumerate(m):
                for x, dark in enumerate(row):
                    if dark:
                        img[(y + 4) * s:(y + 5) * s, (x + 4) * s:(x + 5) * s] = 0
            self.assertEqual(detector.detectAndDecode(img)[0], text)


class ActionCheckTests(unittest.TestCase):
    def test_good_requests(self):
        self.assertEqual(mon.check_action({"do": "control", "action": "avoid"}), {"do": "control", "action": "avoid"})
        self.assertEqual(mon.check_action({"do": "key", "key": "E"}), {"do": "key", "key": "E"})
        self.assertEqual(mon.check_action({"do": "volume", "value": 12})["value"], 12)
        self.assertEqual(mon.check_action({"do": "jnt", "tags": [3, None, ""]})["tags"], [3, None, None])
        self.assertEqual(mon.check_action({"do": "fqk_toggle", "key": 99})["key"], 99)

    def test_bad_requests_are_refused(self):
        for body in (None, [], {"do": "reboot"}, {"do": "control", "action": "power_off"},
                     {"do": "key", "key": "KEY,1,P\rPWR"}, {"do": "key", "key": "Z"},
                     {"do": "volume", "value": 30}, {"do": "squelch", "value": 20}, {"do": "volume", "value": "5"},
                     {"do": "volume", "value": True}, {"do": "jnt", "tags": [None, None, None]},
                     {"do": "jnt", "tags": [1, 2]}, {"do": "jnt", "tags": [100, 1, 1]},
                     {"do": "fqk_toggle", "key": 100}):
            self.assertIsInstance(mon.check_action(body), str, body)


class AudioConversionTests(unittest.TestCase):
    def test_48k_becomes_16k_by_averaging_and_carries_the_rest(self):
        c = mon.RemoteAudioConverter(48000, 16000)
        self.assertEqual((c.factor, c.rate), (3, 16000.0))
        out = array("h")
        out.frombytes(c.convert(array("h", [3, 6, 9, 30, 30, 30, 1])))
        self.assertEqual(list(out), [6, 30])
        out = array("h")
        out.frombytes(c.convert(array("h", [2, 3])))
        self.assertEqual(list(out), [2])                         # (1 + 2 + 3) / 3 with the carried 1

    def test_data_saver_and_rates_that_dont_divide(self):
        self.assertEqual(mon.RemoteAudioConverter(48000, 8000).rate, 8000.0)
        self.assertEqual(mon.RemoteAudioConverter(44100, 16000).rate, 14700.0)
        self.assertEqual(mon.RemoteAudioConverter(8000, 16000).factor, 1)   # SDS200 network audio

    def test_formats_and_channels(self):
        stereo = array("h", [100, -5, 200, -5]).tobytes()
        self.assertEqual(list(mon.pcm_to_s16_mono(stereo, "s16le", 2)), [100, 200])
        f32 = array("f", [0.5, -1.0]).tobytes()
        self.assertEqual(list(mon.pcm_to_s16_mono(f32, "f32le", 1)), [16383, -32767])
        self.assertEqual(list(mon.pcm_to_s16_mono(bytes([128, 255, 0]), "u8", 1)), [0, 127 << 8, -128 << 8])
        s32 = array("i", [1 << 30]).tobytes()
        self.assertEqual(list(mon.pcm_to_s16_mono(s32, "s32le", 1)), [1 << 14])

    def test_listener_sends_the_rate_first_and_drops_when_the_phone_falls_behind(self):
        li = mon.RemoteListener(16000)
        li.feed("s16le", 48000, 1, array("h", [3, 3, 3]).tobytes())
        self.assertEqual(li.chunks.get_nowait(), ("rate", 16000.0))
        self.assertEqual(li.chunks.get_nowait()[0], "pcm")
        for _ in range(300):
            li.feed("s16le", 48000, 1, b"\0\0" * 3)
        self.assertGreater(li.dropped, 0)

    def test_capture_hands_each_piece_to_the_tap(self):
        cap = mon.AudioCapture(None)
        got = []
        cap.taps.append(lambda c, d: got.append((c.fmt_name, d)))
        cap.taps.append(lambda c, d: 1 / 0)                     # a broken tap mustn't stop recording
        cap.fmt_name, cap.rate, cap.channels, cap.frame, cap.bytes_per_sec = "s16le", 48000, 1, 2, 96000
        data = b"\1\0" * 480
        cap.io = type("IO", (), {"readAll": lambda self: type("B", (), {"data": lambda self: data})()})()
        cap.read()
        self.assertEqual(got, [("s16le", data)])
        self.assertEqual(cap.total, len(data))


class ScreenTests(unittest.TestCase):
    def test_screen_for_the_phone(self):
        parsed = mon.parse_screen_reply("011,Palmetto 800,       ,Sheriff\tSouth,*******, ,,0,2,0,0")
        s = mon.remote_screen(parsed, "GST")
        self.assertEqual([l["text"] for l in s["lines"]], ["Palmetto 800", "Sheriff,South", " "])
        self.assertEqual(s["lines"][1]["rev"], "1111111")
        self.assertTrue(s["lines"][1]["big"])
        self.assertEqual(s["led"], mon.LED_HEX["Red"])
        self.assertIsNone(mon.remote_screen(None))


class ServerTests(unittest.TestCase):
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
        # The stub's signals don't deliver; in Qt this hands the request to the GUI thread.
        srv.action_requested = type("Signal", (), {"emit": staticmethod(srv.act)})()
        m.connected = True
        m.info_values = {"Channel": "Sheriff South", "Frequency": "853.862500MHz", "Volume": "9", "Squelch": "2"}

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def get(self, path, key=None):
        req = urllib.request.Request(self.url(path), headers={"X-Key": self.srv.key if key is None else key})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())

    def post(self, body, key=None):
        req = urllib.request.Request(self.url("/api/action"), method="POST", data=json.dumps(body).encode(),
                                     headers={"X-Key": self.srv.key if key is None else key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())

    def test_off_by_default(self):
        m = monitor(fresh=True)
        self.addCleanup(m.remote.shutdown)
        m.remote.start()
        self.assertFalse(m.remote.running)
        self.assertEqual(m.remote.status_text(), "Off")

    def test_page_needs_no_key_but_has_none_in_it(self):
        with urllib.request.urlopen(self.url("/"), timeout=5) as r:
            page = r.read().decode()
            self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
        self.assertIn("SDS100 Remote", page)
        self.assertNotIn(self.srv.key, page)
        with urllib.request.urlopen(self.url("/manifest.json"), timeout=5) as r:
            self.assertEqual(json.loads(r.read())["display"], "standalone")

    def test_state_needs_the_key(self):
        for key in ("", "0" * 32):
            with self.assertRaises(urllib.error.HTTPError) as cm:
                self.get("/api/state", key=key)
            self.assertEqual(cm.exception.code, 401)
        self.get("/api/state?screen=1")
        self.srv.refresh()
        state = self.get("/api/state")
        self.assertEqual(state["info"]["Channel"], "Sheriff South")
        self.assertEqual((state["vol_max"], state["sql_max"]), (15, 15))
        self.assertTrue(state["connected"])
        self.assertEqual(self.srv.phones(), ["127.0.0.1"])
        self.assertTrue(self.srv.screen_wanted)

    def test_too_many_wrong_keys_are_refused_for_a_while(self):
        for _ in range(mon.REMOTE_BAD_KEY_LIMIT):
            with self.assertRaises(urllib.error.HTTPError):
                self.get("/api/state", key="nope")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.get("/api/state")                               # even the right key, for 5 minutes
        self.assertEqual(cm.exception.code, 429)

    def test_addresses_outside_the_network_are_refused(self):
        original = mon.remote_client_allowed
        mon.remote_client_allowed = lambda addr, any_address=False: any_address
        self.addCleanup(setattr, mon, "remote_client_allowed", original)
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(self.url("/"), timeout=5)
        self.assertEqual(cm.exception.code, 403)
        self.m.settings["remote/any_address"] = "true"
        urllib.request.urlopen(self.url("/"), timeout=5).read()

    def test_controls_reach_the_monitor_without_its_questions(self):
        self.m.control = rec = Recorder()
        self.post({"do": "control", "action": "avoid"})
        self.post({"do": "control", "action": "channel_hold"})
        self.assertEqual(rec.calls, ["avoid_now", "channel_hold"])
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post({"do": "control", "action": "erase"})
        self.assertEqual(cm.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError):
            self.post({"do": "control", "action": "scan"}, key="bad")
        self.assertEqual(len(rec.calls), 2)

    def test_keys_volume_and_squelch(self):
        self.m.send_key = keys = Recorder()
        self.post({"do": "key", "key": "5"})
        self.assertEqual(keys.calls, ["5"])
        self.post({"do": "volume", "value": 11})
        self.post({"do": "squelch", "value": 3})
        self.assertEqual(self.m.audio_pending, {"VOL": 11, "SQL": 3})     # sent 0.3 s later, like the slider

    def test_nothing_is_sent_while_the_scanner_is_disconnected(self):
        self.m.connected = False
        self.m.send_key = keys = Recorder()
        self.post({"do": "key", "key": "5"})
        self.assertEqual(keys.calls, [])
        self.assertIn("isn't connected", self.srv.message)

    def test_number_tag_jump(self):
        self.m.queue = sent = Recorder(True)
        self.post({"do": "jnt", "tags": [2, None, 15]})
        self.assertEqual(sent.calls, ["JNT,2,,15"])
        self.m.route_reply("REPLY: JNT,OK")
        self.assertIn("✓ Went to number tag 2/—/15.", self.srv.message)

    def test_quick_keys_read_and_toggle(self):
        self.m.queue = sent = Recorder(True)
        self.post({"do": "fqk_read"})
        self.assertEqual(sent.calls, ["FQK"])
        statuses = [0] * 100
        statuses[1], statuses[2] = 2, 1
        self.srv.fqk_reply(",".join(map(str, statuses)))
        self.post({"do": "fqk_toggle", "key": 2})
        self.assertEqual(sent.calls[-1], "FQK," + ",".join(map(str, [0, 2, 2] + [0] * 97)))
        self.post({"do": "fqk_toggle", "key": 5})                # not in use: nothing sent
        self.assertEqual(len(sent.calls), 2)
        self.srv.fqk_reply("OK")                                 # accepted → read back
        self.assertEqual(sent.calls[-1], "FQK")
        self.srv.refresh()
        self.assertEqual([q["key"] for q in self.get("/api/state")["fqk"]], [1, 2])

    def frames(self, response, count):
        out = []
        while len(out) < count:
            head = response.read(8)
            if len(head) < 8:
                break
            if head[:1] == b"R":
                out.append(("R", struct.unpack("<f", head[4:])[0]))
            elif head[:1] == b"P":
                n = struct.unpack("<I", head[4:])[0]
                out.append(("P", response.read(n)))
        return out

    def test_audio_stream(self):
        req = urllib.request.Request(self.url("/api/audio?rate=16000"), headers={"X-Key": self.srv.key})
        r = urllib.request.urlopen(req, timeout=5)
        for _ in range(50):
            if self.srv.listeners:
                break
            time.sleep(0.02)
        self.assertEqual(len(self.srv.listeners), 1)
        cap = type("Cap", (), {"fmt_name": "s16le", "rate": 48000, "channels": 2})()
        self.srv.audio_tap(cap, array("h", [300, 0] * 30).tobytes())
        frames = self.frames(r, 2)
        self.assertEqual(frames[0], ("R", 16000.0))
        pcm = array("h")
        pcm.frombytes(frames[1][1])
        self.assertEqual(list(pcm), [300] * 10)
        r.close()
        self.srv.shutdown()
        for _ in range(100):
            if not self.srv.listeners:
                break
            time.sleep(0.02)
        self.assertEqual(self.srv.listeners, [])

    def test_audio_can_be_turned_off_and_is_limited(self):
        self.m.settings["remote/audio"] = "false"
        req = urllib.request.Request(self.url("/api/audio"), headers={"X-Key": self.srv.key})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(cm.exception.code, 403)
        self.m.settings["remote/audio"] = "true"
        self.srv.listeners = [object()] * mon.REMOTE_MAX_LISTENERS
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(cm.exception.code, 503)
        self.srv.listeners = []

    def test_new_key_unpairs(self):
        old = self.srv.key
        self.srv.new_key()
        self.assertNotEqual(self.srv.key, old)
        self.assertEqual(len(self.srv.key), 32)
        with self.assertRaises(urllib.error.HTTPError):
            self.get("/api/state", key=old)


class MonitorTests(unittest.TestCase):
    def test_replies_feed_the_phone(self):
        m = monitor(fresh=True)
        m.queue = Recorder(True)
        route = m.route_reply
        route("REPLY: GST,011,Palmetto 800,       ,Sheriff South,*******, ,,0,2,0,0")
        self.assertEqual(m.remote_screen_now["lines"][1]["text"], "Sheriff South")
        route("REPLY: FQK," + ",".join(["2"] + ["0"] * 99))
        self.assertEqual(m.remote_fqk[0], 2)
        m.pending_jnt = "2/—/15"
        route("REPLY: JNT,NG")
        self.assertIn("Nothing has number tag 2/—/15", m.remote.message)

    def test_screen_is_polled_while_a_phone_shows_it(self):
        m = monitor(fresh=True)
        thread = type("T", (), {"isRunning": lambda self: True, "screen_enabled": False, "screen_ms": 0,
                                "screen_cmd": ""})()
        m.thread, m.connected = thread, True
        m.screen_mirror.isVisible = lambda: False
        m.remote.set_screen_wanted(True)
        self.assertTrue(thread.screen_enabled)
        self.assertEqual(thread.screen_ms, 500)
        m.remote.set_screen_wanted(False)
        self.assertFalse(thread.screen_enabled)

    def test_settings_page_and_menu(self):
        self.assertIn("remote", mon.SETTINGS_PAGE_IDS)
        m = monitor(fresh=True)
        w = mon.SettingsWindow(m)
        w.show_page("remote")
        self.assertIn("remote", w.pages)
        keys = [f.key for f in w.pages["remote"]["fields"]]
        self.assertEqual(keys, ["remote/enabled", "remote/audio", "remote/port", "remote/any_address"])
        source = Path(mon.__file__).read_text(encoding="utf-8")
        self.assertIn('addAction("Phone Remote…", lambda: self.open_settings("remote"))', source)


class PageScriptTests(unittest.TestCase):
    def test_script_is_valid_javascript(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("node isn't installed")
        script = re.search(r"<script>(.*)</script>", mon.REMOTE_PAGE, re.S).group(1)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(script)
        result = subprocess.run([node, "--check", f.name], capture_output=True, text=True)
        Path(f.name).unlink()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_page_only_asks_for_known_actions_and_keys(self):
        page = mon.REMOTE_PAGE
        self.assertEqual(set(re.findall(r'data-c="(\w+)"', page)), set(mon.REMOTE_CONTROLS))
        keys = {k.replace("&lt;", "<").replace("&gt;", ">") for k in re.findall(r'data-k="([^"]+)"', page)}
        self.assertEqual(keys, mon.REMOTE_KEYS)


if __name__ == "__main__":
    unittest.main()
