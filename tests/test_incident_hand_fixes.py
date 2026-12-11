# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.18: fixing incidents by hand: merge several (searchable), new incident from calls, add calls, split off the
calls you pick, move a call; the fixes are kept by call and undone with Undo My Changes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import mon, monitor
from test_incident_fixes import DAY, make_day, title

FIRE_START = f"{DAY} 09:00:00|Fire Dispatch"
PW = f"{DAY} 13:00:00|Public Works"


def build(edits=None):
    recs = mon.receptions_with_units(DAY)
    found = mon.build_incidents(recs, set(), min_calls=3, edits=edits)
    for inc in found:
        inc["summary"] = mon.summarize_incident(inc, None, (), title)
    return sorted(found, key=lambda i: i["start"])


def by_first(incidents, cid):
    return next(i for i in incidents if i["ids"][0] == cid)


class HandFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make_day()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(mon, "INCIDENT_EDITS_FILE", Path(self.tmp.name) / "incident_edits.json")
        p.start()
        self.addCleanup(p.stop)
        self.auto = build()
        self.fire, self.ems = self.auto            # 09:00 fire (5 calls), 11:00 EMS (3 calls)

    def test_day_as_expected(self):
        self.assertEqual([len(i["ids"]) for i in self.auto], [5, 3])
        self.assertNotIn(PW, {c for i in self.auto for c in i["ids"]})       # a call in no incident

    def test_merge_hours_apart(self):
        edits = mon.incident_merge(mon.empty_incident_edits(), [self.fire["ids"], self.ems["ids"]])
        merged = build(edits)
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]["ids"]), 8)
        self.assertTrue(merged[0]["edited"])

    def test_merge_three(self):
        edits = mon.incident_make(mon.empty_incident_edits(), [PW], {})
        third = by_first(build(edits), PW)
        mon.incident_merge(edits, [self.fire["ids"], self.ems["ids"], third["ids"]])
        self.assertEqual([len(i["ids"]) for i in build(edits)], [9])

    def test_new_incident_from_calls(self):
        ems_last = self.ems["ids"][-1]
        cids = [PW, ems_last]
        edits = mon.incident_make(mon.empty_incident_edits(), cids, mon.incident_staying(self.auto, cids))
        found = build(edits)
        made = next(i for i in found if PW in i["ids"])
        self.assertEqual(sorted(made["ids"]), sorted(cids))
        rest = next(i for i in found if self.ems["ids"][0] in i["ids"])
        self.assertEqual(rest["ids"], self.ems["ids"][:2])                     # kept, though under 3 calls
        self.assertEqual(len(found), 3)

    def test_split_off_picked_calls(self):
        picked = [self.fire["ids"][1], self.fire["ids"][3]]                   # not "this call and every later one"
        edits = mon.incident_make(mon.empty_incident_edits(), picked, mon.incident_staying(self.auto, picked))
        found = build(edits)
        made = next(i for i in found if picked[0] in i["ids"])
        self.assertEqual(made["ids"], picked)
        rest = next(i for i in found if FIRE_START in i["ids"])
        self.assertEqual(rest["ids"], [c for c in self.fire["ids"] if c not in picked])
        self.assertEqual(len(found), 3)

    def test_move_a_call(self):
        edits = mon.incident_move(mon.empty_incident_edits(), [PW], FIRE_START, {})
        fire = by_first(build(edits), FIRE_START)
        self.assertIn(PW, fire["ids"])
        moved = self.ems["ids"][0]
        mon.incident_move(edits, [moved], FIRE_START, mon.incident_staying(build(edits), [moved]))
        found = build(edits)
        self.assertIn(moved, by_first(found, FIRE_START)["ids"])
        self.assertEqual(next(i for i in found if self.ems["ids"][1] in i["ids"])["ids"], self.ems["ids"][1:])

    def test_headline_stays_with_the_incident(self):
        edits = mon.empty_incident_edits()
        edits["headlines"][FIRE_START] = "Structure fire 100 Main"
        edits["notes"][FIRE_START] = "my note"
        mon.incident_make(edits, [FIRE_START], mon.incident_staying(self.auto, [FIRE_START]))
        rest = next(i for i in build(edits) if self.fire["ids"][1] in i["ids"])
        self.assertEqual(rest["headline_override"], "Structure fire 100 Main")
        self.assertEqual(rest["note"], "my note")

    def test_merge_then_split_off_keeps_the_merge(self):
        edits = mon.incident_merge(mon.empty_incident_edits(), [self.fire["ids"], self.ems["ids"]])
        merged = build(edits)
        mon.incident_make(edits, [FIRE_START], mon.incident_staying(merged, [FIRE_START]))
        sizes = sorted(len(i["ids"]) for i in build(edits))
        self.assertEqual(sizes, [1, 7])            # the join moved to a call that stayed

    def test_a_call_moved_again_leaves_its_group(self):
        edits = mon.incident_make(mon.empty_incident_edits(), [PW, self.ems["ids"][2]],
                                  mon.incident_staying(self.auto, [self.ems["ids"][2]]))
        mon.incident_move(edits, [PW], FIRE_START, {})
        self.assertNotIn(PW, [c for g in edits["groups"] for c in g])
        self.assertEqual(edits["moves"][PW], FIRE_START)

    def test_saved_cleaned_and_undone(self):
        edits = mon.incident_make(mon.empty_incident_edits(), [PW, self.ems["ids"][2]],
                                  mon.incident_staying(self.auto, [self.ems["ids"][2]]))
        mon.save_incident_edits(DAY, edits)
        back = mon.load_incident_edits(DAY)
        self.assertEqual(back["groups"], edits["groups"])
        self.assertEqual(back["keeps"], edits["keeps"])
        made = next(i for i in build(back) if PW in i["ids"])
        mon.forget_incident_edits(back, made)
        self.assertEqual(back["groups"], [])
        self.assertFalse(any(PW in i["ids"] for i in build(back)))
        bad = mon.clean_incident_edits({"groups": [["a"], "x", [1, "b"]], "moves": {"a": "a", "b": "c", "d": 5},
                                        "keeps": [[]]})
        self.assertEqual(bad["groups"], [["a"], ["b"]])
        self.assertEqual(bad["moves"], {"b": "c"})
        self.assertEqual(bad["keeps"], [])

    def test_old_files_still_load(self):
        Path(mon.INCIDENT_EDITS_FILE).write_text(json.dumps({DAY: {"removed": [PW]}}), encoding="utf-8")
        e = mon.load_incident_edits(DAY)
        self.assertEqual((e["groups"], e["keeps"], e["moves"]), ([], [], {}))

    def test_search_every_word(self):
        hay = mon.incident_search_text(dict(self.fire, summary=dict(self.fire["summary"],
                                                                    codes=[("10-89", "Bomb threat", 1)])), title)
        self.assertTrue(mon.matches_words(hay, mon.search_words("10-89 engine")))
        self.assertTrue(mon.matches_words(hay, mon.search_words("BOMB  ladder")))
        self.assertTrue(mon.matches_words(hay, mon.search_words("09:00")))
        self.assertFalse(mon.matches_words(hay, mon.search_words("10-89 medic")))

    def test_accuracy_counts_the_new_fixes(self):
        edits = mon.incident_make(mon.empty_incident_edits(), [PW], {})
        with mock.patch.object(mon, "receptions_with_units", return_value=mon.receptions_with_units(DAY)):
            self.assertIsNotNone(mon.incident_accuracy_day(DAY, edits=edits))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make_day()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(mon, "INCIDENT_EDITS_FILE", Path(self.tmp.name) / "incident_edits.json")
        p.start()
        self.addCleanup(p.stop)
        self.w = monitor(fresh=True)
        self.w.unit_title = title
        self.win = mon.IncidentsWindow(self.w)
        self.win.reload()
        self.assertTrue(self.win.show_day(DAY))

    def sizes(self):
        return sorted(len(i["ids"]) for i in self.win.incidents)

    def test_window_fixes(self):
        win = self.win
        self.assertEqual(self.sizes(), [3, 5])
        fire, ems = sorted(win.incidents, key=lambda i: i["start"])
        win.merge([fire, ems], ask=False)
        self.assertEqual(self.sizes(), [8])
        merged = win.incidents[0]
        win.make_incident([merged["ids"][0]])
        self.assertEqual(self.sizes(), [1, 7])
        big = next(i for i in win.incidents if len(i["ids"]) == 7)
        win.move_calls([PW], big)
        self.assertEqual(self.sizes(), [1, 8])
        self.assertTrue(mon.load_incident_edits(DAY)["moves"])

    def test_pickers_fill_and_search(self):
        win = self.win
        calls = mon.CallPickDialog(win, win.recs, win.incidents, "t", "p", "OK", title, checked=[PW])
        self.assertEqual([mon.call_id(r) for r in calls.visible], [PW])           # calls in no incident
        calls.show_kind.setCurrentIndex(1)
        calls.fill()
        self.assertEqual(len(calls.visible), len(win.recs))
        calls.search.setText("ladder")
        calls.fill()
        shown = [mon.call_id(r) for r in calls.visible]
        self.assertTrue(shown)
        self.assertNotIn(PW, shown)                    # no Ladder in the Public Works call or where it is
        self.assertEqual(calls.chosen(), [PW])
        picks = mon.IncidentPickDialog(win, win.incidents, "t", "p", "MERGE", title, several=True)
        self.assertEqual(len(picks.visible), 2)
        picks.search.setText("medic transporting")
        picks.fill()
        self.assertEqual(len(picks.visible), 1)

    def test_from_history(self):
        with mock.patch.object(mon.IncidentsWindow, "new_incident_from_calls") as new:
            self.win.from_history(PW, "new")
        new.assert_called_once_with(checked=[PW])
        with mock.patch.object(mon.IncidentsWindow, "move_calls") as move:
            self.win.from_history(PW, "add")
        move.assert_called_once_with([PW])
        self.assertFalse(self.win.show_day("1999-01-01"))


if __name__ == "__main__":
    unittest.main()
