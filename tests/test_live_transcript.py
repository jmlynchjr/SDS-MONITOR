# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.12: the Live Transcript panel: settings, what it shows, its look in every theme, and how it is shown."""
import unittest
from pathlib import Path
from unittest import mock

from support import mon, monitor

SOURCE = Path(mon.__file__).read_text(encoding="utf-8")


def row(start="2026-12-05 14:32:05", system="Greenville", dept="Fire", channel="FD Dispatch", tg="TGID:1201",
        units="", text="Engine 12 respond to Main Street", name="143205_FD_Dispatch.mp3"):
    return [start, system, dept, channel, tg, units, "4.2", name, text, "small.en", start]


class Store:
    def __init__(self, **values):
        self.values = {"live_transcript/" + k: v for k, v in values.items()}

    def value(self, key, default=None):
        return self.values.get(key, default)


class Options(unittest.TestCase):
    def test_defaults(self):
        s = Store()
        for key, default in mon.LIVE_TRANSCRIPT_DEFAULTS.items():
            self.assertEqual(mon.live_transcript_option(s, key), default, key)

    def test_settings_file_text_and_limits(self):
        s = Store(on_top="false", click_through="true", lines="40", size="10", opacity="5", newest="sideways",
                  clear_after="-3")
        self.assertIs(mon.live_transcript_option(s, "on_top"), False)
        self.assertIs(mon.live_transcript_option(s, "click_through"), True)
        self.assertEqual(mon.live_transcript_option(s, "lines"), 12)
        self.assertEqual(mon.live_transcript_option(s, "size"), 60)
        self.assertEqual(mon.live_transcript_option(s, "opacity"), 30)      # never fully see-through
        self.assertEqual(mon.live_transcript_option(s, "newest"), "bottom")
        self.assertEqual(mon.live_transcript_option(s, "clear_after"), 0)

    def test_command_line(self):
        self.assertEqual(mon.live_transcript_command(["sds100-monitor", "--toggle-transcript"]), "toggle")
        self.assertEqual(mon.live_transcript_command(["x", "--show-transcript"]), "show")
        self.assertEqual(mon.live_transcript_command(["x", "--hide-transcript"]), "hide")
        self.assertIsNone(mon.live_transcript_command(["x"]))
        self.assertIsNone(mon.live_transcript_command(["x", "--transcript"]))

    def test_shortcut_written_as_qt_does(self):
        self.assertEqual(mon.normal_shortcut("ctrl+shift+l"), "Ctrl+Shift+L")
        self.assertEqual(mon.normal_shortcut(" Meta + F9 "), "Meta+F9")
        self.assertEqual(mon.normal_shortcut("super+t"), "Meta+T")
        self.assertEqual(mon.normal_shortcut(""), "")


class Wrapping(unittest.TestCase):
    measure = staticmethod(len)

    def test_lines_fit(self):
        lines = mon.wrap_words("Engine 12 respond to 400 Main Street for a structure fire", 20, self.measure)
        self.assertTrue(all(len(line) <= 20 for line in lines), lines)
        self.assertEqual(" ".join(lines), "Engine 12 respond to 400 Main Street for a structure fire")

    def test_long_word_is_broken_and_breaks_kept(self):
        lines = mon.wrap_words("A\nsupercalifragilistic", 8, self.measure)
        self.assertEqual(lines[0], "A")
        self.assertTrue(all(len(line) <= 8 for line in lines))
        self.assertEqual("".join(lines[1:]), "supercalifragilistic")

    def test_empty(self):
        self.assertEqual(mon.wrap_words("", 10, self.measure), [""])


class Entries(unittest.TestCase):
    def test_what_a_call_shows(self):
        e = mon.live_transcript_entry(row(), opts=mon.LIVE_TRANSCRIPT_DEFAULTS)
        self.assertEqual(e["time"], "14:32:05")
        self.assertEqual(e["where"], "FD Dispatch · TGID:1201")
        self.assertEqual(e["body"], "Engine 12 respond to Main Street")
        self.assertEqual(e["key"], "143205_FD_Dispatch.mp3")
        meta = mon.live_transcript_meta(e, mon.LIVE_TRANSCRIPT_DEFAULTS)
        self.assertIn("14:32:05", meta)
        self.assertNotIn("14:32:05", mon.live_transcript_meta(e, dict(mon.LIVE_TRANSCRIPT_DEFAULTS, time=False)))

    def test_no_speech_left_out_unless_asked(self):
        self.assertIsNone(mon.live_transcript_entry(row(text=""), opts=mon.LIVE_TRANSCRIPT_DEFAULTS))
        e = mon.live_transcript_entry(row(text=""), opts=dict(mon.LIVE_TRANSCRIPT_DEFAULTS, silent=True))
        self.assertEqual(e["body"], "(no speech)")
        self.assertTrue(e["silent"])

    def test_conventional_channel_without_talkgroup(self):
        e = mon.live_transcript_entry(row(tg="—", channel="County Fire 1"), opts=mon.LIVE_TRANSCRIPT_DEFAULTS)
        self.assertEqual(e["where"], "County Fire 1")

    def test_ten_codes_and_a_broken_decoder(self):
        codes = lambda text, where: [("10-8", "10-8", "In service", "APCO")]
        e = mon.live_transcript_entry(row(text="Engine 12 10-8"), codes=codes, opts=mon.LIVE_TRANSCRIPT_DEFAULTS)
        self.assertEqual(e["codes"], "10-8 In service")

        def broken(text, where):
            raise ValueError("no list")
        e = mon.live_transcript_entry(row(), codes=broken, opts=mon.LIVE_TRANSCRIPT_DEFAULTS)
        self.assertEqual(e["codes"], "")


class Looks(unittest.TestCase):
    KEYS = {"style", "bg", "text", "dim", "accent", "on_accent", "line", "glow", "decor", "title_font", "body_font"}

    def tearDown(self):
        mon.THEME = mon.Theme("dark")

    def test_every_theme_has_a_readable_look(self):
        for mode in mon.THEME_MODES:
            mon.THEME = mon.Theme(mode)
            look = mon.live_transcript_look(mon.THEME.mode)
            self.assertEqual(set(look), self.KEYS, mode)
            for key in ("bg", "text", "dim", "accent", "on_accent", "line"):
                self.assertRegex(look[key], r"^#[0-9a-fA-F]{6}$", f"{mode} {key}")
            ratio = mon.contrast(mon._rgb(look["text"]), mon._rgb(look["bg"]))
            self.assertGreaterEqual(ratio, 4.5, f"{mode}: text {look['text']} on {look['bg']}")

    def test_framed_themes_use_their_frame_style(self):
        for mode in mon.FRAME_MODES:
            mon.THEME = mon.Theme(mode)
            self.assertEqual(mon.live_transcript_look(mon.THEME.mode)["style"], mon.frame_style(mode))
        mon.THEME = mon.Theme("crt_amber")
        self.assertEqual(mon.live_transcript_look("crt_amber")["text"], mon.CRT_PALETTES["crt_amber"]["bright"])
        mon.THEME = mon.Theme("light")
        self.assertIsNone(mon.live_transcript_look("light")["style"])


class Panel(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.dock = self.w.live_transcript

    def test_is_a_panel_of_the_main_window(self):
        self.assertIn(self.dock, self.w.docks)
        self.assertIn('self.setObjectName("dockTranscript")', SOURCE)       # its place is saved with the others
        self.assertIsInstance(self.dock, mon.QDockWidget)

    def test_new_transcripts_arrive(self):
        view = self.dock.view
        view.entries = []
        self.w.transcript_ready(row())
        self.assertEqual([e["key"] for e in view.entries], ["143205_FD_Dispatch.mp3"])
        self.w.transcript_ready(row(text="Engine 12 on scene"))              # the same call again: replaced
        self.assertEqual(len(view.entries), 1)
        self.assertEqual(view.entries[0]["body"], "Engine 12 on scene")
        for i in range(20):
            view.add(row(name=f"call{i}.mp3"))
        self.assertEqual(len(view.entries), 21)                          # 1.2.15: the day's calls are kept
        self.assertEqual(view.entries[-1]["key"], "call19.mp3")

    def test_a_broken_panel_never_stops_transcription(self):
        with mock.patch.object(self.dock.view, "add", side_effect=RuntimeError("deleted")), \
                mock.patch.object(self.w, "check_alerts") as alerts:
            self.w.transcript_ready(row())
        alerts.assert_called_once()

    def test_clear_after(self):
        view = self.dock.view
        view.last_added = 100.0
        opts = dict(mon.LIVE_TRANSCRIPT_DEFAULTS, clear_after=30)
        with mock.patch.object(mon.time, "monotonic", return_value=120.0):
            self.assertFalse(view.cleared(opts))
        with mock.patch.object(mon.time, "monotonic", return_value=131.0):
            self.assertTrue(view.cleared(opts))
        self.assertFalse(view.cleared(dict(opts, clear_after=0)))

    def test_show_hide_and_commands(self):
        with mock.patch.object(self.dock, "show") as show, mock.patch.object(self.dock, "hide") as hide:
            self.assertTrue(self.w.show_live_transcript(True))
            self.assertFalse(self.w.show_live_transcript(False))
            show.assert_called()
            hide.assert_called()
        with mock.patch.object(self.w, "show_live_transcript") as sl:
            self.w.live_transcript_command("toggle")
            self.w.live_transcript_command("show")
            self.w.live_transcript_command("hide")
            self.w.live_transcript_command("explode")
        self.assertEqual([c.args for c in sl.call_args_list], [(None,), (True,), (False,)])

    def test_keypad_key(self):
        self.assertIn("win:transcript", mon.KEYPAD_ACTION_LABELS)
        with mock.patch.object(self.w, "show_live_transcript") as sl:
            self.w.macro_keypad.run("win:transcript")
        sl.assert_called_once_with()

    def test_options_from_the_menu_are_saved(self):
        self.w.set_live_transcript_option("click_through", True)
        self.assertEqual(self.w.settings.value("live_transcript/click_through"), "true")
        self.w.set_live_transcript_option("size", 160)
        self.assertEqual(mon.live_transcript_option(self.w.settings, "size"), 160)
        self.w.set_live_transcript_option("click_through", False)

    def test_theme_change_restyles_it(self):
        with mock.patch.object(self.dock, "restyle") as restyle:
            self.w.set_theme_option("mode", "crt_green")
            self.w.set_theme_option("mode", "dark")
        self.assertGreaterEqual(restyle.call_count, 2)

    def test_settings_page(self):
        self.assertIn(("live_transcript", "Live Transcript", "transcription"), mon.SETTINGS_PAGES)
        with mock.patch.object(self.w.sdrtrunk, "start"), mock.patch.object(self.w.gqrx, "start"), \
                mock.patch.object(self.w.gps, "start"):
            self.w.open_settings("live_transcript")
            win = self.w.settings_window
            field = next(f for f in win.pages["live_transcript"]["fields"] if f.key == "live_transcript/shortcut")
            field.widget.setText("ctrl+alt+y")
            with mock.patch.object(field, "value", return_value=mon.normal_shortcut("ctrl+alt+y")):
                self.assertTrue(win.apply(), win.message.text())
        self.assertEqual(self.w.settings.value("live_transcript/shortcut"), "Ctrl+Alt+Y")


class SecondStart(unittest.TestCase):
    def test_the_running_monitor_takes_the_command(self):
        self.assertIn('words[0] == "transcript"', SOURCE)
        self.assertIn("window.live_transcript_command(words[1])", SOURCE)
        self.assertIn('message=f"transcript {transcript_command}" if transcript_command else "show"', SOURCE)


if __name__ == "__main__":
    unittest.main()
