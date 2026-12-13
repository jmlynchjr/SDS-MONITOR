# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.13a: weather alerts (SAME) from an RTL-SDR of their own, through rtl_fm (stand-ins here for rtl_fm,
rtl_test and the audio player)."""
import json
import subprocess
import sys
import tempfile
import textwrap
import types
import time
import unittest
from pathlib import Path

from support import mon, monitor
import test_same

try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False

DEVICES = [(0, "Realtek RTL2838UHIDIR", "00000800"), (1, "Realtek RTL2838UHIDIR", "00001090"),
           (2, "RTLSDRBlog Blog V4", "00000001")]


def script(body):
    path = Path(tempfile.mkdtemp()) / "fake.py"
    path.write_text(textwrap.dedent(body))
    return [sys.executable, "-u", str(path)]


def wait_for(test, seconds=8):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.02)
    return False


class ListingTests(unittest.TestCase):
    def test_rtl_test_listing(self):
        out = ("Found 3 device(s):\n  0:  Realtek, RTL2838UHIDIR, SN: 00000800\n"
               "  1:  Realtek, RTL2838UHIDIR, SN: 00001090\n  2:  RTLSDRBlog, Blog V4, SN: 00000001\n\n"
               "Using device 0: Generic RTL2832U OEM\nusb_claim_interface error -6\nFailed to open rtlsdr device #0.\n")
        old = mon.shutil.which
        mon.shutil.which = lambda name: "/usr/bin/" + name
        self.addCleanup(setattr, mon.shutil, "which", old)
        run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, stdout="", stderr=out)
        self.assertEqual(mon.rtl_devices(run), DEVICES)
        mon.shutil.which = lambda name: None
        self.assertIsNone(mon.rtl_devices(run))

    def test_problems_in_plain_words(self):
        self.assertIn("in use by another program", mon.rtl_fm_problem("usb_claim_interface error -6", 1))
        self.assertIn("plugged in", mon.rtl_fm_problem("No supported devices found.", 1))
        self.assertIn("exit code 3", mon.rtl_fm_problem("", 3))


class LevelTests(unittest.TestCase):
    def test_audio_level(self):
        import math
        from datetime import datetime, timedelta
        ring = mon.AudioRing()
        self.assertIsNone(ring.level())
        t0 = datetime.now()
        loud = b"".join(int(16384 * math.sin(i / 7)).to_bytes(2, "little", signed=True) for i in range(48000))
        for i in range(0, len(loud), 4800):
            ring.add(t0 + timedelta(milliseconds=i // 96), loud[i:i + 4800])
        self.assertAlmostEqual(ring.level(), -9.0, delta=0.5)          # a sine at half scale: about -9 dBFS
        ring.add(datetime.now(), b"\0\0" * 48000)
        self.assertLess(ring.level(), -80)


class RadioTests(unittest.TestCase):
    def setUp(self):
        self.m = monitor(fresh=True)
        self.m.weather.shutdown()
        s = self.m.settings
        s.setValue("same/enabled", "true")
        s.setValue("same/device", "00001090")
        s.setValue("same/frequency", "162400000")
        s.setValue("same/counties", "Greenville SC")
        self.tmp = Path(tempfile.mkdtemp())
        old_dir = mon.MODE_ALERT_DIR
        mon.MODE_ALERT_DIR = self.tmp
        self.addCleanup(setattr, mon, "MODE_ALERT_DIR", old_dir)
        self.sent = []
        self.m.notify = lambda title, text, category="alert": self.sent.append((title, category))

    def radio(self, rtl_fm, players=(), devices=DEVICES):
        w = mon.WeatherRadio(self.m, rtl_fm=rtl_fm, players=players, devices=lambda: devices)
        # The test stand-in for Qt doesn't deliver signals between objects; real Qt queues this one to the
        # main thread. Deliver it directly here.
        w.same_event = types.SimpleNamespace(emit=w.handle_same)
        self.addCleanup(w.shutdown)
        return w

    @unittest.skipUnless(HAVE_NUMPY, "numpy isn't installed")
    def test_alert_heard_played_and_recorded(self):
        audio = b"".join(int(v).to_bytes(2, "little", signed=True) for v in test_same.alert_audio())
        blob = self.tmp / "alert.raw"
        blob.write_bytes(audio)
        args = self.tmp / "args.json"
        rtl_fm = script(f"""
            import json, sys, time
            json.dump(sys.argv[1:], open({str(args)!r}, "w"))
            sys.stderr.write("Found 3 device(s)\\nTuner gain set to automatic.\\n"); sys.stderr.flush()
            data = open({str(blob)!r}, "rb").read()
            for i in range(0, len(data), 9600):
                sys.stdout.buffer.write(data[i:i + 9600]); sys.stdout.flush(); time.sleep(0.01)
            time.sleep(30)
        """)
        heard = self.tmp / "played.raw"
        player = script(f"""
            import sys
            with open({str(heard)!r}, "wb") as f:
                for chunk in iter(lambda: sys.stdin.buffer.read(4800), b""):
                    f.write(chunk); f.flush()
        """)
        w = self.radio(rtl_fm, players=(player,))
        jobs = []
        w.encode = lambda raw, path, tags, row: jobs.append((raw, path, tags, row))
        w.start()
        self.assertTrue(wait_for(lambda: self.sent), w.status())
        self.assertEqual(self.sent[0], ("Weather alert: Tornado Warning", "wx_alert"))
        self.assertEqual(json.loads(args.read_text()),
                         ["-d", "1", "-f", "162400000", "-M", "fm", "-s", "48000", "-p", "0", "-"])
        self.assertIn("Listening on 162.400 MHz with the SDR 00001090", w.status())
        self.assertIn("Audio level", w.status())
        self.assertTrue(wait_for(lambda: jobs), w.status())                 # the end-of-message closed it
        raw, path, tags, row = jobs[0]
        self.assertGreater(len(raw), 48000 * 2 * 2)                          # tone and message: seconds of audio
        self.assertEqual(path.name.split("_", 1)[1], "Tornado Warning_wx.mp3")
        self.assertEqual((row[3], row[4], row[5]), ("NOAA Weather Radio", "NOAA Weather Radio", "Tornado Warning"))
        self.assertEqual(tags["genre"], "Weather")
        self.assertTrue(wait_for(lambda: heard.exists() and heard.stat().st_size > 48000))   # played aloud
        self.assertIsNone(w.player)
        log = next(self.tmp.glob("mode_alerts_*.csv")).read_text()
        self.assertIn("Weather alert (SAME)", log)

    @unittest.skipUnless(HAVE_NUMPY, "numpy isn't installed")
    def test_gain_and_correction(self):
        args = self.tmp / "args.json"
        rtl_fm = script(f"""
            import json, sys, time
            json.dump(sys.argv[1:], open({str(args)!r}, "w")); time.sleep(30)
        """)
        self.m.settings.setValue("same/gain", 38)
        self.m.settings.setValue("same/ppm", -12)
        self.m.settings.setValue("same/frequency", "999")                  # not a NOAA frequency: the default
        w = self.radio(rtl_fm)
        w.start()
        self.assertTrue(wait_for(args.exists))
        self.assertEqual(json.loads(args.read_text()),
                         ["-d", "1", "-f", "162550000", "-M", "fm", "-s", "48000", "-p", "-12", "-g", "38", "-"])

    @unittest.skipUnless(HAVE_NUMPY, "numpy isn't installed")
    def test_sdr_in_use(self):
        rtl_fm = script("""
            import sys
            sys.stderr.write("Found 3 device(s)\\nusb_claim_interface error -6\\nFailed to open rtlsdr device #1.\\n")
            sys.exit(1)
        """)
        w = self.radio(rtl_fm)
        w.start()
        self.assertTrue(wait_for(lambda: "in use by another program" in w.problem), w.problem)

    def test_settings_problems(self):
        w = self.radio(["true"], devices=DEVICES + [(3, "Realtek RTL2838UHIDIR", "00000001")])
        if not HAVE_NUMPY:
            return
        self.m.settings.setValue("same/device", "00000001")
        w.start()
        self.assertTrue(wait_for(lambda: "can't be told apart" in w.problem), w.problem)
        self.m.settings.setValue("same/device", "12345678")
        w.start()
        self.assertTrue(wait_for(lambda: "isn't plugged in" in w.problem), w.problem)
        self.m.settings.setValue("same/device", "")
        w.start()
        self.assertIn("Choose the SDR", w.problem)
        w2 = self.radio(["no-such-rtl_fm"])
        w2.start()
        self.assertIn("sudo apt install rtl-sdr", w2.problem)
        self.m.settings.setValue("same/enabled", "false")
        w2.start()
        self.assertEqual(w2.status(), "Off.")

    def test_without_numpy_it_says_so(self):
        old = mon.SameDecoder

        def no_numpy(*a, **k):
            raise ImportError("No module named 'numpy'")
        mon.SameDecoder = no_numpy
        self.addCleanup(setattr, mon, "SameDecoder", old)
        w = self.radio(["true"])
        w.start()
        self.assertIn("sudo apt install python3-numpy", w.problem)
        self.assertIn("numpy", w.status())

    def test_not_your_county_is_silent(self):
        w = self.radio(["true"])
        played = []
        w.start_playing = lambda: played.append(1)
        h = mon.same_parse(test_same.HEADER.replace("045045-045083", "037119"))
        h["copies"] = 3
        from datetime import datetime
        w.handle_same("header", h, datetime(2026, 12, 13, 9, 0))
        self.assertEqual((self.sent, played), ([], []))


if __name__ == "__main__":
    unittest.main()
