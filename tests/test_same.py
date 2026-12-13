# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.12a: weather alerts (SAME) decoded from GQRX's audio. SAME bursts are made here as audio the way a NOAA
Weather Radio station sends them (47 CFR 11.31: 520.83 bits a second, 2083.3 Hz mark, 1562.5 Hz space, bytes
least significant bit first after 16 bytes of 0xAB), then fed to the decoder in GQRX's packet size."""
import math
import random
import unittest
from datetime import datetime, timedelta, timezone

from support import mon

try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False

RATE = 48000
HEADER = "ZCZC-WXR-TOR-045045-045083+0030-3461805-KGSP/NWS-"


def afsk(text, rate=RATE, baud_error=0.0, amplitude=9000, phase=0.0):
    """One burst: preamble + text, continuous-phase AFSK, as 16-bit samples (a list)."""
    data = bytes([0xAB] * 16) + text.encode("ascii")
    bit_len = rate / (mon.SAME_BAUD * (1 + baud_error))
    out, t, acc = [], 0.0, 0.0
    for byte in data:
        for i in range(8):
            bit = (byte >> i) & 1
            f = mon.SAME_MARK if bit else mon.SAME_SPACE
            acc += bit_len
            n = int(round(acc)) - len(out)
            for _ in range(n):
                phase += 2 * math.pi * f / rate
                out.append(int(amplitude * math.sin(phase)))
    return out


def silence(seconds, rate=RATE):
    return [0] * int(seconds * rate)


def tone(freq, seconds, rate=RATE, amplitude=6000):
    return [int(amplitude * math.sin(2 * math.pi * freq * n / rate)) for n in range(int(seconds * rate))]


def alert_audio(header=HEADER, damage=None, baud_error=0.0):
    copies = []
    for i in range(3):
        text = header
        if damage is not None and i == damage:
            text = header[:12] + "#" + header[13:20] + "X" + header[21:]
        copies += afsk(text, baud_error=baud_error) + silence(1.0)
    return (silence(0.5) + copies + tone(1050, 2.0) + silence(0.5)
            + sum((afsk("NNNN", baud_error=baud_error) + silence(1.0) for _ in range(3)), []) + silence(0.5))


def run(samples, noise=0.0, seed=7, start=datetime(2026, 12, 12, 18, 5, 0)):
    rng = random.Random(seed)
    if noise:
        samples = [max(-32768, min(32767, int(s + rng.gauss(0, noise)))) for s in samples]
    events = []
    clock = {"t": start}
    dec = mon.SameDecoder(RATE, on_event=lambda k, v, w: events.append((k, v, w)), clock=lambda: clock["t"])
    data = b"".join(int(s).to_bytes(2, "little", signed=True) for s in samples)
    step = 1024                                     # GQRX sends about 1 kB a packet
    for i in range(0, len(data), step):
        clock["t"] = start + timedelta(seconds=i / 2 / RATE)
        dec.feed(data[i:i + step])
    clock["t"] += timedelta(seconds=10)
    dec.tick()
    return events, dec


class ParseTests(unittest.TestCase):
    def test_header(self):
        h = mon.same_parse(HEADER, now=datetime(2026, 12, 12, 18, 30, tzinfo=timezone.utc))
        self.assertEqual((h["org"], h["event"], h["event_name"], h["sender"]),
                         ("WXR", "TOR", "Tornado Warning", "KGSP/NWS"))
        self.assertEqual(h["places"], ["045045", "045083"])
        self.assertEqual(h["place_names"], ["Greenville County, SC", "Spartanburg County, SC"])
        self.assertEqual(h["issued"], datetime(2026, 12, 12, 18, 5, tzinfo=timezone.utc))
        self.assertEqual(h["expires"] - h["issued"], timedelta(minutes=30))

    def test_places_and_years(self):
        self.assertEqual(mon.same_place("345045"), "NE Greenville County, SC")
        self.assertEqual(mon.same_place("045000"), "all of South Carolina")
        self.assertEqual(mon.same_place("099999"), "FIPS 099999")
        new_year = mon.same_issued("3652350", now=datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc))
        self.assertEqual(new_year.year, 2026)                  # sent just before midnight on 31 December

    def test_not_headers(self):
        for text in ("", "ZCZC-WXR", "hello", "ZCZC-WXR-TOR-045045+0030-9991805-KGSP/NWS-"):
            self.assertIsNone(mon.same_parse(text), text)

    def test_vote(self):
        bad = HEADER[:15] + "9" + HEADER[16:]
        self.assertEqual(mon.same_vote([bad, HEADER, HEADER]), HEADER)
        a, b, c = HEADER[:13] + "Q" + HEADER[14:], HEADER[:30] + "Q" + HEADER[31:], HEADER[:40] + "Q" + HEADER[41:]
        self.assertEqual(mon.same_vote([a, b, c]), HEADER)     # three different damaged copies → voted
        self.assertEqual(mon.same_vote([HEADER]), HEADER)
        self.assertIsNone(mon.same_vote(["garbage"]))

    def test_county_filter(self):
        self.assertEqual(mon.same_county_filter("045045\n45083\nGreenville SC\nSpartanburg County, SC"),
                         {"45045", "45083"})
        self.assertEqual(mon.same_county_filter("Nowhere ZZ"), set())

    def test_wanted(self):
        h = mon.same_parse(HEADER)
        self.assertTrue(mon.same_wanted(h, set(), "no_tests"))
        self.assertTrue(mon.same_wanted(h, {"45045"}, "warnings"))
        self.assertFalse(mon.same_wanted(h, {"37119"}, "all"))
        self.assertTrue(mon.same_wanted(mon.same_parse(HEADER.replace("045045-045083", "045000")), {"45045"}, "all"))
        rwt = mon.same_parse(HEADER.replace("TOR", "RWT"))
        self.assertFalse(mon.same_wanted(rwt, set(), "no_tests"))
        self.assertTrue(mon.same_wanted(rwt, set(), "all"))
        watch = mon.same_parse(HEADER.replace("TOR", "TOA"))
        self.assertFalse(mon.same_wanted(watch, set(), "warnings"))
        self.assertTrue(mon.same_wanted(watch, set(), "warnings_watches"))
        sps = mon.same_parse(HEADER.replace("TOR", "SPS"))
        self.assertFalse(mon.same_wanted(sps, set(), "warnings_watches"))

    def test_every_county_loads(self):
        self.assertGreater(len(mon.same_counties()), 3100)


@unittest.skipUnless(HAVE_NUMPY, "numpy isn't installed")
class DecoderTests(unittest.TestCase):
    def test_clean_alert(self):
        events, dec = run(alert_audio())
        kinds = [k for k, _v, _w in events]
        self.assertEqual(kinds, ["header", "eom"], events)
        h = events[0][1]
        self.assertEqual((h["raw"], h["copies"]), (HEADER, 2))
        self.assertEqual(h["event_name"], "Tornado Warning")

    def test_noisy_and_off_speed(self):
        events, _ = run(alert_audio(baud_error=0.004), noise=2500)       # about 8 dB SNR, 0.4 % fast
        self.assertEqual([k for k, _v, _w in events], ["header", "eom"], events)
        self.assertEqual(events[0][1]["raw"], HEADER)

    def test_a_damaged_copy_is_outvoted(self):
        events, _ = run(alert_audio(damage=0))
        self.assertEqual(events[0][1]["raw"], HEADER)

    def test_rebroadcast_is_not_news(self):
        audio = alert_audio()
        events, dec = run(audio + silence(2.0) + alert_audio())
        self.assertEqual([k for k, _v, _w in events].count("header"), 1)

    def test_voice_and_noise_alone_give_nothing(self):
        rng = random.Random(3)
        speechy = [int(4000 * math.sin(2 * math.pi * (300 + 200 * math.sin(n / 3000)) * n / RATE)
                       + rng.gauss(0, 1500)) for n in range(RATE * 6)]
        events, _ = run(speechy)
        self.assertEqual(events, [])

    def test_header_without_end_of_message(self):
        audio = silence(0.3) + afsk(HEADER) + silence(1.0) + afsk(HEADER) + silence(1.0) + afsk(HEADER) + silence(0.3)
        events, _ = run(audio)
        self.assertEqual([k for k, _v, _w in events], ["header"])


class ReceiverTests(unittest.TestCase):
    def test_alert_is_logged_sent_and_recorded(self):
        import tempfile
        from pathlib import Path
        from support import monitor
        m = monitor(fresh=True)
        w = m.weather
        tmp = Path(tempfile.mkdtemp())
        old_dir = mon.MODE_ALERT_DIR
        mon.MODE_ALERT_DIR = tmp
        self.addCleanup(setattr, mon, "MODE_ALERT_DIR", old_dir)
        sent, recorded = [], []
        m.notify = lambda title, text, category="alert": sent.append((title, text, category))
        w.record = lambda header, start, end, wait=False: recorded.append((header["event_name"], start, end))
        w.start_playing = lambda: None
        w.audio = mon.AudioRing()
        m.settings.setValue("same/counties", "Greenville SC")
        m.settings.setValue("same/events", "no_tests")
        m.settings.setValue("same/frequency", "162475000")
        when = datetime(2026, 12, 12, 13, 5, 10)
        h = mon.same_parse(HEADER)
        h["copies"], h["heard"] = 3, when
        w.handle_same("header", h, when)
        self.assertEqual(sent[0][0], "Weather alert: Tornado Warning")
        self.assertEqual(sent[0][2], "wx_alert")
        self.assertIn("Greenville County, SC", sent[0][1])
        log = (tmp / "mode_alerts_2026-12-12.csv").read_text()
        self.assertIn("Weather alert (SAME)", log)
        self.assertIn("162.475", log)
        self.assertIn(HEADER, log)
        w.handle_same("eom", None, when + timedelta(seconds=40))
        self.assertEqual(recorded, [("Tornado Warning", when, when + timedelta(seconds=40))])
        other = mon.same_parse(HEADER.replace("045045-045083", "037119"))
        other["copies"] = 3
        w.handle_same("header", other, when + timedelta(minutes=5))
        self.assertEqual(len(sent), 1)                               # logged, not sent: not our county
        self.assertEqual((tmp / "mode_alerts_2026-12-12.csv").read_text().count("Weather alert (SAME)"), 2)

    def test_settings_page_is_listed(self):
        self.assertIn(("same", "Weather alerts (SAME)", "receivers"), mon.SETTINGS_PAGES)
        self.assertEqual([c[1] for c in mon.SAME_FREQUENCY_CHOICES][0], "162.400 MHz (WX2)")
        self.assertEqual(len(mon.SAME_FREQUENCY_CHOICES), 7)


if __name__ == "__main__":
    unittest.main()
