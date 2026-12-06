# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.16: transcription that learns from your corrections."""
import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from support import Settings, mon, monitor

SOURCE = Path(mon.__file__).read_text(encoding="utf-8")
ROW = ["2026-12-05 09:00:00", "", "5", "Greenville Co", "Fire", "FD Dispatch", "", "", "", "", "", "", "5.0",
       "090000_A.mp3"]
GROUP = mon.learn_group("Greenville Co", "Fire", "FD Dispatch")


def learning(**options):
    s = Settings()
    for k, v in options.items():
        s.setValue(f"learning/{k}", v)
    return mon.Learning(s, tempfile.mkdtemp())


class Pairs(unittest.TestCase):
    def test_word_fixes(self):
        self.assertEqual(mon.correction_pairs("Engine 12 on scene at pleasant berg road",
                                              "Engine 12 on scene at Pleasantburg Road"),
                         [("pleasant berg", "Pleasantburg")])

    def test_not_learned(self):
        self.assertEqual(mon.correction_pairs("go to the station", "go two the station"), [])     # common words
        self.assertEqual(mon.correction_pairs("engine twelve", "Engine twelve."), [])            # capitals
        self.assertEqual(mon.correction_pairs("copy that dispatch", "Medic 4 is clearing the hospital now"), [])
        self.assertEqual(mon.correction_pairs("medic en route", "Medic 7 en route"), [])         # would grow
        self.assertEqual(mon.correction_pairs("", "Pleasantburg"), [])


class Rules(unittest.TestCase):
    def test_made_by_itself_after_two(self):
        lr = learning()
        self.assertEqual(lr.learn("units to pleasant berg road", "units to Pleasantburg Road", GROUP),
                         [("pleasant berg", "Pleasantburg")])
        self.assertEqual(lr.apply("at pleasant berg now", GROUP), ("at pleasant berg now", []))
        lr.learn("pleasant berg fire", "Pleasantburg fire", GROUP)
        text, fixes = lr.apply("at Pleasant  Berg, now", GROUP)
        self.assertEqual(text, "at Pleasantburg, now")
        self.assertEqual(fixes, [["pleasant berg", "Pleasantburg"]])
        self.assertEqual(lr.data()["rules"]["pleasant berg"]["used"], 1)
        self.assertEqual(lr.apply("pleasant bergen", GROUP)[1], [])                  # whole words only
        again = mon.Learning(lr.settings, lr.folder)                                 # kept on disk
        self.assertEqual(again.data()["rules"]["pleasant berg"]["count"], 2)

    def test_undo_turns_it_off(self):
        lr = learning(auto_after=1)
        lr.learn("at pleasant berg", "at Pleasantburg")
        self.assertEqual(lr.apply("pleasant berg")[0], "Pleasantburg")
        lr.learn("at Pleasantburg road", "at pleasant berg road")
        rule = lr.data()["rules"]["pleasant berg"]
        self.assertTrue(rule["off"])
        self.assertEqual(lr.status(rule)[0], "off")
        self.assertEqual(lr.apply("pleasant berg")[1], [])
        lr.set_off("pleasant berg", False)
        self.assertEqual(lr.apply("pleasant berg")[0], "Pleasantburg")

    def test_different_fix_starts_over(self):
        lr = learning()
        lr.learn("wade hamlin blvd", "Wade Hampton blvd")
        lr.learn("wade hamlin blvd", "Wade Hampton blvd")
        self.assertEqual(lr.status(lr.data()["rules"]["hamlin"])[0], "auto")
        lr.learn("wade hamlin blvd", "Wade Hamlet blvd")
        self.assertEqual(lr.data()["rules"]["hamlin"]["count"], 1)
        self.assertEqual(lr.data()["rules"]["hamlin"]["meant"], "Hamlet")

    def test_options(self):
        lr = learning(on="false")
        self.assertEqual(lr.learn("pleasant berg", "Pleasantburg"), [])
        lr = learning(auto_after=0)
        lr.learn("pleasant berg x", "Pleasantburg x")
        lr.learn("pleasant berg x", "Pleasantburg x")
        self.assertEqual(lr.apply("pleasant berg")[1], [])
        self.assertIn("off", lr.status(lr.rules()[0])[1])

    def test_add_and_forget(self):
        lr = learning()
        lr.add_rule("Seneca  Falls", "Seneca Falls Road")
        self.assertEqual(lr.apply("to seneca falls")[0], "to Seneca Falls Road")
        with self.assertRaises(ValueError):
            lr.add_rule("", "x")
        lr.forget("seneca falls")
        self.assertEqual(lr.rules(), [])


class Names(unittest.TestCase):
    WORDS = [[0, .2, " Medic", .95], [.2, .4, " 7", .97], [.4, .6, " to", .99], [.6, .8, " Pelham", .93],
             [.8, 1, " Road,", .91], [1, 1.2, " near", .99], [1.2, 1.4, " Verdae", .4], [1.4, 1.6, " Copy.", .99],
             [1.6, 1.8, " Dispatch", .99], [1.8, 2, " Okay", .99]]

    def test_confident_names(self):
        self.assertEqual(mon.confident_names(self.WORDS), ["Pelham Road"])    # Medic starts it; Verdae unsure
        words = [[0, .1, " Units", .99]] + self.WORDS
        self.assertEqual(mon.confident_names(words), ["Medic 7", "Pelham Road"])
        self.assertEqual(mon.confident_names([[0, 1, " Units"], [1, 2, " Pelham"]]), [])   # no confidence

    def test_prompt_words(self):
        lr = learning()
        words = [[0, .1, " Units", .99]] + self.WORDS
        for _ in range(2):
            lr.heard_call(GROUP, words)
        self.assertEqual(lr.group_words(GROUP), [])
        lr.heard_call(GROUP, words)
        self.assertEqual(lr.group_words(GROUP), ["Medic 7", "Pelham Road"])
        lr.learn("at pleasant berg", "at Pleasantburg", GROUP)
        lr.learn("at pleasant berg", "at Pleasantburg", "Other|x|y")
        self.assertEqual(lr.prompt_words(GROUP)[0], "Pleasantburg")
        self.assertEqual(lr.prompt_words("Other|x|y"), ["Pleasantburg"])
        lr.forget_word(GROUP, "Medic 7")
        self.assertNotIn("Medic 7", lr.prompt_words(GROUP))
        self.assertEqual(learning(prompt="false").prompt_words(GROUP), [])

    def test_whisper_prompt(self):
        p = mon.build_transcribe_prompt(ROW, "Wade Hampton", ["Engine 12"], learned=["Pleasantburg", "Pelham Road"])
        self.assertEqual(p, "FD Dispatch, Fire, Greenville Co, Pleasantburg, Pelham Road, Wade Hampton, Engine 12.")
        many = [f"Name{i:03d}" for i in range(100)]
        p = mon.build_transcribe_prompt(ROW, "Wade Hampton", [], learned=many)
        self.assertIn("Wade Hampton", p)                         # learned words leave room for your vocabulary
        self.assertNotIn("Name099", p)

    def test_group_names(self):
        self.assertEqual(GROUP, "Greenville Co|Fire|FD Dispatch")
        self.assertEqual(mon.learn_group_name(GROUP), "FD Dispatch • Fire • Greenville Co")
        self.assertEqual(mon.learn_group("—", "", "Ch 1"), "||Ch 1")


class InTheMonitor(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.w.learning = learning(auto_after=1)
        day = mon.AUDIO_DIR / "2026-12-05"
        day.mkdir(parents=True, exist_ok=True)
        (day / "090000_A.mp3").write_bytes(b"ID3 fake audio")
        self.training = Path(tempfile.mkdtemp())
        patcher = mock.patch.object(mon, "TRAINING_DIR", self.training)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_new_call_is_fixed_and_marked(self):
        self.w.learning.learn("at pleasant berg", "at Pleasantburg", GROUP)
        t = mon.Transcriber(self.w)
        t.inflight = (1, ROW, None)
        t.transcribed = mock.Mock()
        words = [[0, .5, " Engine", .9], [.5, 1, " to", .9], [1, 1.5, " pleasant", .3], [1.5, 2, " berg", .3]]
        with mock.patch.object(t, "pump"):
            t.handle({"type": "result", "id": 1, "text": "Engine to pleasant berg", "words": words})
        tr = mon.read_transcripts("2026-12-05")["090000_A.mp3"]
        self.assertEqual(tr[8], "Engine to Pleasantburg")
        self.assertEqual(mon.learned_fixes(tr), [["pleasant berg", "Pleasantburg"]])
        self.assertEqual(mon.learned_spans(tr[8], mon.learned_fixes(tr)), [(10, 12)])
        prompt = t.job_prompt(ROW)
        self.assertIn("Pleasantburg", prompt)

    def test_correction_teaches_and_keeps_training(self):
        tr = mon.make_transcript_row(ROW, "Medic to pleasant berg road", "small.en")
        before = tr[8]
        tr[8], tr[9] = "Medic to Pleasantburg Road", "small.en (corrected)"
        self.assertEqual(self.w.learn_correction(tr, before), [("pleasant berg", "Pleasantburg")])
        self.assertTrue((self.training / "audio" / "090000_A.mp3").exists())
        with (self.training / "metadata.csv").open(encoding="utf-8") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], mon.TRAINING_HEADERS)
        self.assertEqual(rows[1][:3], ["audio/090000_A.mp3", "Medic to Pleasantburg Road", before])
        self.assertEqual(rows[1][5], "small.en")
        tr[8] = "Medic 4 to Pleasantburg Road"                 # corrected again: one row, first wording kept
        self.w.learn_correction(tr, "Medic to Pleasantburg Road")
        self.assertEqual(mon.training_stats()[0], 1)
        self.assertEqual(mon.training_rows()["audio/090000_A.mp3"][2], before)
        self.w.learning.settings.setValue("learning/training", "false")
        tr[7] = "other.mp3"
        self.w.learn_correction(tr, before)
        self.assertEqual(mon.training_stats()[0], 1)

    def test_hooks_are_in_place(self):
        for text in ("self.monitor.learn_correction(row, before)", "self.monitor.learn_correction(saved, ",
                     'learned_btn = QPushButton("LEARNED…")', '("learning", "Learning", "transcription")'):
            self.assertIn(text, SOURCE)

    def test_dialog_and_settings_page(self):
        self.w.learning.learn("at pleasant berg", "at Pleasantburg", GROUP)
        dialog = mon.LearnedDialog(None, self.w.learning)
        self.assertEqual(dialog.rule_keys, ["pleasant berg"])
        with mock.patch.object(self.w.sdrtrunk, "start"), mock.patch.object(self.w.gqrx, "start"), \
                mock.patch.object(self.w.gps, "start"):
            self.w.open_settings("learning")
            keys = {f.key for f in self.w.settings_window.pages["learning"]["fields"]}
        self.assertEqual(keys, {"learning/on", "learning/auto_after", "learning/prompt", "learning/groups",
                                "learning/training"})


if __name__ == "__main__":
    unittest.main()
