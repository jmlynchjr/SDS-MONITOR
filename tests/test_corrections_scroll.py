# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.15: suggested corrections (the Monitor's own checks + the model's list) and scrolling the Live Transcript."""
import time
import types
import unittest
from unittest import mock

from support import mon, monitor

TEXT = "Engine twelve on seen at Pleasantberg Road, medic four en route, ladder one two copy"
NAMES = ["Engine 12", "Medic 4", "Ladder 12", "Dispatch"]


class OwnChecks(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(mon.number_value(["twelve"]), "12")
        self.assertEqual(mon.number_value(["one", "two"]), "12")
        self.assertEqual(mon.number_value(["twenty", "one"]), "21")
        self.assertEqual(mon.number_value(["4"]), "4")
        self.assertEqual(mon.number_value(["niner"]), "9")
        self.assertIsNone(mon.number_value(["road"]))

    def test_call_signs_and_close_words(self):
        fixes = mon.local_corrections(TEXT, NAMES, ["Pleasantburg", "Wade Hampton"], ["seen", "pleasantberg"])
        found = {(h, m) for h, m, _w in fixes}
        self.assertIn(("Engine twelve", "Engine 12"), found)
        self.assertIn(("medic four", "Medic 4"), found)
        self.assertIn(("ladder one two", "Ladder 12"), found)
        self.assertIn(("Pleasantberg", "Pleasantburg"), found)
        fixed = mon.apply_corrections(TEXT, fixes)
        self.assertEqual(fixed, "Engine 12 on seen at Pleasantburg Road, Medic 4 en route, Ladder 12 copy")

    def test_nothing_made_up(self):
        self.assertEqual(mon.local_corrections("Engine 12 on scene", NAMES, ["Pleasantburg"]), [])
        self.assertEqual(mon.local_corrections("engine nine respond", NAMES, []), [])     # no Engine 9 here
        self.assertEqual(mon.local_corrections("copy that", [], []), [])

    def test_model_lines(self):
        reply = 'Here you go:\n1. on seen => on scene\n"in route" -> en route\nfoo => bar\n- copy → copy'
        self.assertEqual(mon.parse_corrections(reply, TEXT), [("on seen", "on scene", "AI")])
        self.assertEqual(mon.parse_corrections("NONE", TEXT), [])
        self.assertEqual(mon.parse_corrections("", TEXT), [])

    def test_whole_words_only(self):
        self.assertEqual(mon.apply_corrections("seen unseen", [("seen", "scene", "AI")]), "scene unseen")


class Suggest(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.ai = self.w.ai
        self.ai.finished = types.SimpleNamespace(emit=lambda *a: self.ai._done(*a), connect=lambda *a: None)
        self.w.unit_names.entries = {"1": {"name": "Engine 12"}, "2": {"name": "Medic 4"}}
        self.w.settings.setValue("transcribe/vocabulary", "Pleasantburg")

    def tearDown(self):
        self.w.settings.setValue("ai/backend", "off")

    def wait(self):
        end = time.monotonic() + 5
        while self.ai.pending and time.monotonic() < end:
            time.sleep(0.01)

    def test_with_the_assistant_off_the_own_checks_still_work(self):
        got = []
        self.ai.suggest_correction(TEXT, "FD", lambda r, e: got.append((r, e)))
        result, error = got[0]
        self.assertIsNone(error)
        self.assertIn("Engine 12", result["text"])
        self.assertIn("Pleasantburg", result["text"])
        self.assertIn("off", result["note"])

    def test_the_model_list_is_added(self):
        self.w.settings.setValue("ai/backend", "ollama")
        got, prompts = [], []
        with mock.patch.object(mon, "ai_request",
                               side_effect=lambda o, s, p, *a, **k: prompts.append(p) or "on seen => on scene"):
            self.ai.suggest_correction(TEXT, "FD", lambda r, e: got.append((r, e)), ["seen"])
            self.wait()
        result, error = got[0]
        self.assertIsNone(error)
        self.assertIn("Engine 12 on scene", result["text"])
        self.assertIn(("on seen", "on scene", "AI"), result["changes"])
        self.assertIn("unsure of these words, so check them first: seen", prompts[0])
        self.assertIn("10-1, 10-2, 10-3", prompts[0])

    def test_no_answer_falls_back_to_own_checks(self):
        self.w.settings.setValue("ai/backend", "ollama")
        got = []
        with mock.patch.object(mon, "ai_request", side_effect=mon.AiError("no answer")):
            self.ai.suggest_correction(TEXT, "FD", lambda r, e: got.append((r, e)))
            self.wait()
        result, error = got[0]
        self.assertIsNone(error)
        self.assertIn("didn't answer", result["note"])
        self.assertIn("Engine 12", result["text"])


class Scroll(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.view = self.w.live_transcript.view
        self.view.entries = [{"key": str(i), "body": f"call {i}"} for i in range(30)]
        self.view.back = 0

    def test_shows_the_newest_and_scrolls_back(self):
        self.assertEqual([e["key"] for e in self.view.window_entries(3)], ["27", "28", "29"])
        self.view.scroll_by(5)
        self.assertEqual([e["key"] for e in self.view.window_entries(3)], ["22", "23", "24"])
        self.view.scroll_by(1000)
        self.assertEqual([e["key"] for e in self.view.window_entries(3)], ["0", "1", "2"])
        self.view.scroll_by(-1000)
        self.assertEqual(self.view.back, 0)

    def test_new_calls_dont_move_what_you_scrolled_to(self):
        self.view.scroll_by(2)
        before = [e["key"] for e in self.view.window_entries(3)]
        row = ["2026-12-05 19:00:00", "S", "D", "Ch", "TG", "", "3", "new.mp3", "New call words", "small.en", ""]
        with mock.patch.object(mon, "live_transcript_entry", return_value={"key": "new", "body": "x"}):
            self.view.add(row)
        self.assertEqual([e["key"] for e in self.view.window_entries(3)], before)
        self.assertEqual(self.view.back, 3)

    def test_keeps_the_days_calls(self):
        self.assertEqual(mon.LIVE_TRANSCRIPT_KEEP, 200)
        with open(mon.__file__, encoding="utf-8") as f:
            source = f.read()
        self.assertIn("Back to the Newest Call", source)
        self.assertIn("def wheelEvent(self, event)", source)


if __name__ == "__main__":
    unittest.main()
