# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""Font choice (v1.2.6): the program's font and fixed-width font in Settings → Appearance."""
import unittest

from support import mon, monitor


class FakeSettings:
    def __init__(self, values):
        self.values = values

    def value(self, key, default=None):
        return self.values.get(key, default)


class FontTests(unittest.TestCase):
    def tearDown(self):
        mon.CHOSEN_FONTS.update(ui="", mono="")

    def test_system_default_comes_first(self):
        self.assertEqual(mon.font_choices()[0], ("", "System default"))
        self.assertEqual(mon.font_choices(fixed=True)[0], ("", "System default"))

    def test_chosen_fonts_are_used(self):
        mon.apply_fonts(FakeSettings({"font/family": "Noto Serif", "font/mono": "Hack"}))
        self.assertEqual(mon.CHOSEN_FONTS, {"ui": "Noto Serif", "mono": "Hack"})
        mon.apply_fonts(FakeSettings({}))
        self.assertEqual(mon.CHOSEN_FONTS, {"ui": "", "mono": ""})

    def test_odd_saved_values_mean_system_default(self):
        mon.apply_fonts(FakeSettings({"font/family": None, "font/mono": 12}))
        self.assertEqual(mon.CHOSEN_FONTS, {"ui": "", "mono": ""})

    def test_drawn_text_follows_the_chosen_font(self):
        seen = []
        real = mon.QFont
        try:
            class Font:
                StyleHint = real.StyleHint

                def __init__(self, *a):
                    seen.append(a[0])

                def setStyleHint(self, *a):
                    pass
            mon.QFont = Font
            mon.CHOSEN_FONTS["ui"] = "Noto Serif"
            mon.tf("Sans", 10)
            mon.tf("Monospace", 10)
            mon.CHOSEN_FONTS["mono"] = "Hack"
            mon.mono_font()
            mon.CHOSEN_FONTS["mono"] = ""
            mon.mono_font()
        finally:
            mon.QFont = real
        self.assertEqual(seen, ["Noto Serif", "Monospace", "Hack", "Monospace"])

    def test_fixed_width_logs_follow_a_change(self):
        class Log:
            font = None

            def setFont(self, f):
                self.font = f
        log = Log()
        mon.use_mono_font(log)
        self.assertIn(log, mon.MONO_WIDGETS)
        before = log.font
        mon.apply_fonts(FakeSettings({"font/mono": "Hack"}))
        self.assertIsNot(log.font, before)

    def test_settings_page_has_the_fonts(self):
        self.assertIn('SettingField("font/family", "Font", "choice"', mon.Path(mon.__file__).read_text())
        w = monitor(fresh=True)
        self.assertTrue(callable(w.apply_fonts_now))


if __name__ == "__main__":
    unittest.main()
