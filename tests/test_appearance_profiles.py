# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""Appearance profiles (v1.2.7): save, load and delete everything on Settings → Appearance."""
import json
import unittest

from support import mon, monitor


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.w.apply_window_options = lambda: None
        self.w.settings.setValue("appearance/profiles", "")

    def tearDown(self):
        mon.THEME = mon.Theme("dark")
        mon.CHOSEN_FONTS.update(ui="", mono="")

    def test_save_keeps_every_appearance_setting(self):
        self.assertTrue(self.w.save_appearance_profile("Night desk"))
        saved = self.w.appearance_profiles()["Night desk"]
        self.assertEqual(sorted(saved), sorted(mon.APPEARANCE_KEYS))
        self.assertEqual(saved["theme/mode"], mon.THEME.choice)
        self.assertEqual(self.w.settings.value("appearance/current"), "Night desk")
        self.assertFalse(self.w.save_appearance_profile("   "))

    def test_load_uses_it_everywhere(self):
        values = dict(self.w.appearance_now(), **{"theme/mode": "crt_amber", "theme/size": "large",
                                                   "font/family": "Noto Serif", "window/fullscreen": "true"})
        self.w.save_appearance_profile("Big amber", values)
        applied = []
        self.w.apply_window_options = lambda: applied.append("window")
        result = self.w.load_appearance_profile("Big amber")
        self.assertEqual(result["theme/mode"], "crt_amber")
        self.assertEqual((mon.THEME.mode, mon.THEME.size), ("crt_amber", "large"))
        self.assertEqual(mon.CHOSEN_FONTS["ui"], "Noto Serif")
        self.assertEqual(self.w.settings.value("window/fullscreen"), "true")
        self.assertEqual(applied, ["window"])
        self.assertTrue(self.w.lcars_frame.was_active)
        self.assertIsNone(self.w.load_appearance_profile("Missing"))

    def test_unknown_values_fall_back(self):
        self.w.settings.setValue("appearance/profiles", json.dumps(
            {"Odd": {"theme/mode": "plaid", "theme/accent": "mauve", "theme/size": "huge"}}))
        result = self.w.load_appearance_profile("Odd")
        self.assertEqual((result["theme/mode"], result["theme/accent"], result["theme/size"]),
                         ("dark", "blue", "normal"))

    def test_delete_and_damaged_storage(self):
        self.w.save_appearance_profile("A")
        self.w.save_appearance_profile("B")
        self.assertTrue(self.w.delete_appearance_profile("A"))
        self.assertFalse(self.w.delete_appearance_profile("A"))
        self.assertEqual(list(self.w.appearance_profiles()), ["B"])
        for raw in ("not json", "[1, 2]", json.dumps({"X": 5})):
            self.w.settings.setValue("appearance/profiles", raw)
            self.assertEqual(self.w.appearance_profiles(), {})

    def test_menu_lists_profiles(self):
        self.w.save_appearance_profile("Daytime")
        added = []
        menu = self.w.profile_menu
        menu.clear = lambda: added.clear()
        real = menu.addAction
        menu.addAction = lambda text: added.append(text) or real(text)
        self.w.build_profile_menu()
        self.assertEqual(added[0], "Daytime")
        self.assertIn("Save Current Appearance As…", added)

    def test_page_controls_take_a_loaded_profile(self):
        f = mon.SettingField("theme/mode", "Mode", "choice", "dark", choices=list(mon.THEME_MODES.items()))
        shown = []

        class Combo:
            def findData(self, v):
                return 3 if v == "night" else -1

            def itemData(self, n):
                return None

            def count(self):
                return 5

            def setCurrentIndex(self, i):
                shown.append(i)

            def addItem(self, *a):
                shown.append(("added",) + a)
        f.widget = Combo()
        f.show_value("night")
        f.show_value("Some Font")
        self.assertEqual(shown, [3, ("added", "Some Font (not installed)", "Some Font"), 4])


if __name__ == "__main__":
    unittest.main()
