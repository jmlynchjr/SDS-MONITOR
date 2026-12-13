# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.11a: Tools → FCC License Lookup. A small FCC file built with the field positions of the FCC's ULS Public
Access Database Definitions (HD, EN, LO, FR; 1-based positions in the comments), read and searched."""
import io
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from support import mon


def record(kind, size, **positions):
    """A pipe-separated record; positions are the FCC's 1-based field numbers (p5=call sign …)."""
    fields = [""] * size
    fields[0] = kind
    for key, value in positions.items():
        fields[int(key[1:]) - 1] = str(value)
    return "|".join(fields)


def fcc_zip(path):
    hd = [record("HD", 60, p2=1001, p5="KAB123", p6="A", p7="PW", p9="05/01/2030"),
          record("HD", 60, p2=1002, p5="WQXY999", p6="A", p7="IG", p9="01/01/2029"),
          record("HD", 60, p2=1003, p5="KZZ000", p6="C", p7="PW", p9="01/01/2020"),     # cancelled
          record("HD", 60, p2=1004, p5="KNC555", p6="A", p7="PW", p9="01/01/2031")]     # North Carolina
    en = [record("EN", 30, p2=1001, p5="KAB123", p6="CL", p8="Contact Person"),
          record("EN", 30, p2=1001, p5="KAB123", p6="L", p8="Greenville County Fire"),
          record("EN", 30, p2=1002, p5="WQXY999", p6="L", p9="Jane", p11="Doe"),
          record("EN", 30, p2=1003, p5="KZZ000", p6="L", p8="Old Licence"),
          record("EN", 30, p2=1004, p5="KNC555", p6="L", p8="Charlotte PD")]
    lo = [record("LO", 51, p2=1001, p5="KAB123", p9=1, p13="Greenville", p14="Greenville", p15="SC",
                 p20=34, p21=51, p22=0.0, p23="N", p24=82, p25=24, p26=0.0, p27="W", p43="Paris Mtn"),
          record("LO", 51, p2=1001, p5="KAB123", p9=2, p14="Greenville", p15="SC", p16=40),   # mobiles, no coords
          record("LO", 51, p2=1002, p5="WQXY999", p9=1, p13="Spartanburg", p15="SC",
                 p20=34, p21=57, p22=0.0, p23="N", p24=81, p25=56, p26=0.0, p27="W"),
          record("LO", 51, p2=1003, p5="KZZ000", p9=1, p15="SC", p20=34, p21=50, p23="N", p24=82, p25=20, p27="W"),
          record("LO", 51, p2=1004, p5="KNC555", p9=1, p15="NC", p20=35, p21=13, p23="N", p24=80, p25=50, p27="W")]
    fr = [record("FR", 30, p2=1001, p5="KAB123", p7=1, p9="FB2", p11="154.43000000"),
          record("FR", 30, p2=1001, p5="KAB123", p7=2, p9="MO", p11="154.43000000"),
          record("FR", 30, p2=1001, p5="KAB123", p7=1, p9="FB2", p11="155.10000000"),
          record("FR", 30, p2=1002, p5="WQXY999", p7=1, p9="FB", p11="154.43125000"),
          record("FR", 30, p2=1003, p5="KZZ000", p7=1, p9="FB", p11="154.43000000"),
          record("FR", 30, p2=1004, p5="KNC555", p7=1, p9="FB", p11="154.43000000")]
    with zipfile.ZipFile(path, "w") as z:
        for name, rows in (("HD.dat", hd), ("EN.dat", en), ("LO.dat", lo), ("FR.dat", fr), ("counts", ["x"])):
            z.writestr(name, "\r\n".join(rows) + "\r\n")
    return path


class HelperTests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(mon.fcc_states("sc, NC nc;ga x california"), ["SC", "NC", "GA"])

    def test_degrees_and_distance(self):
        self.assertAlmostEqual(mon.fcc_degrees("34", "51", "0", "N"), 34.85)
        self.assertAlmostEqual(mon.fcc_degrees("82", "24", "0", "W"), -82.4)
        self.assertIsNone(mon.fcc_degrees("", "", "", "N"))
        self.assertAlmostEqual(mon.distance_km(34.85, -82.4, 34.95, -81.9333), 44.0, delta=1.5)


class ImportSearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.zip = fcc_zip(self.tmp / "l_LMpriv.zip")
        self.db = self.tmp / "fcc.sqlite"
        self.notes = []
        self.counts = mon.fcc_import(self.zip, ["SC"], self.db, progress=self.notes.append)

    def test_import_keeps_active_licences_in_the_states(self):
        self.assertEqual(self.counts["licenses"], 2)              # cancelled and NC left out
        self.assertEqual(self.counts["frequencies"], 4)
        info = mon.fcc_info(self.db)
        self.assertEqual((info["states"], info["licenses"]), ("SC", "2"))
        self.assertTrue(any("Reading frequencies" in n for n in self.notes))
        self.assertFalse((self.tmp / "fcc.sqlite.new").exists())

    def test_search_nearest_first_with_tolerance(self):
        res = mon.fcc_search(154.43, 34.85, -82.40, None, self.db)
        calls = [r["call"] for r in res]
        self.assertEqual(calls[0], "KAB123")
        self.assertIn("WQXY999", calls)                         # 154.43125 is within 2.5 kHz
        self.assertNotIn("KZZ000", calls)
        first = res[0]
        self.assertEqual((first["name"], first["service"], first["class"]), ("Greenville County Fire", "PW", "repeater"))
        self.assertLess(first["km"], 0.1)
        self.assertIn("Paris Mtn", first["place"])
        self.assertEqual(first["url"], "https://wireless2.fcc.gov/UlsApp/UlsSearch/license.jsp?licKey=1001")
        jane = next(r for r in res if r["call"] == "WQXY999")
        self.assertEqual(jane["name"], "Jane Doe")
        mobile = [r for r in res if r["call"] == "KAB123" and r["class"] == "mobile"]
        self.assertEqual(len(mobile), 1)                       # no coordinates: the licence's base distance
        self.assertLess(mobile[0]["km"], 0.1)

    def test_radius_and_no_location(self):
        near = mon.fcc_search(154.43, 34.85, -82.40, 10, self.db)
        self.assertEqual({r["call"] for r in near}, {"KAB123"})
        anywhere = mon.fcc_search(154.43, None, None, None, self.db)
        self.assertTrue(all(r["km"] is None for r in anywhere))
        self.assertEqual(mon.fcc_search(160.0, 34.85, -82.40, None, self.db), [])

    def test_more_states_and_cancel(self):
        counts = mon.fcc_import(self.zip, ["SC", "NC"], self.db)
        self.assertEqual(counts["licenses"], 3)
        stop = threading.Event()
        stop.set()
        with self.assertRaises(InterruptedError):
            mon.fcc_import(self.zip, ["SC"], self.tmp / "other.sqlite", stop=stop)
        self.assertEqual(mon.fcc_info(self.tmp / "missing.sqlite"), {})


class DownloadTests(unittest.TestCase):
    class Response(io.BytesIO):
        def __init__(self, data):
            super().__init__(data)
            self.headers = {"Content-Length": str(len(data))}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.close()

    def test_download_checks_it_is_a_zip(self):
        tmp = Path(tempfile.mkdtemp())
        data = fcc_zip(tmp / "src.zip").read_bytes()
        seen = []
        dest = mon.fcc_download("https://example.invalid/l_LMpriv.zip", tmp / "fcc/l_LMpriv.zip",
                                progress=lambda d, t: seen.append((d, t)), opener=lambda req, timeout: self.Response(data))
        self.assertTrue(zipfile.is_zipfile(dest))
        self.assertEqual(seen[-1], (len(data), len(data)))
        with self.assertRaises(OSError):
            mon.fcc_download("https://example.invalid/x", tmp / "bad.zip",
                             opener=lambda req, timeout: self.Response(b"<html>moved</html>"))
        self.assertFalse((tmp / "bad.zip").exists())
        self.assertFalse((tmp / "bad.zip.part").exists())

    def test_the_fcc_address(self):
        self.assertEqual(mon.FCC_URL, "https://data.fcc.gov/download/pub/uls/complete/l_LMpriv.zip")


class MenuTests(unittest.TestCase):
    def test_history_menu_and_tools_menu(self):
        source = Path(mon.__file__).read_text(encoding="utf-8")
        self.assertIn('"Look Up in FCC Licenses…"', source)
        self.assertIn('"FCC License Lookup…"', source)


if __name__ == "__main__":
    unittest.main()
