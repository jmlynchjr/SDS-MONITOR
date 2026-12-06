# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""Full screen and the title bar (v1.2.5): View menu, Settings → Appearance, saved for next time."""
import unittest

from support import mon, monitor


class WindowOptionTests(unittest.TestCase):
    def test_defaults(self):
        w = monitor(fresh=True)
        self.assertFalse(w.window_option("fullscreen"))
        self.assertTrue(w.window_option("titlebar"))

    def test_options_are_saved_and_applied(self):
        w = monitor(fresh=True)
        calls = []
        w.showFullScreen = lambda: calls.append("full")
        w.showNormal = lambda: calls.append("normal")
        w.show = lambda: calls.append("show")
        w.setWindowFlag = lambda flag, on: calls.append(("frameless", on))
        w.set_window_option("fullscreen", True)
        self.assertTrue(w.window_option("fullscreen"))
        self.assertEqual(calls, ["full"])
        w.set_window_option("fullscreen", False)
        self.assertEqual(calls[-1], "normal")
        calls.clear()
        w.set_window_option("titlebar", False)
        self.assertFalse(w.window_option("titlebar"))
        self.assertEqual(calls, [("frameless", True), "show"])
        self.assertTrue(w.frameless)
        calls.clear()
        w.apply_window_options()                  # nothing changed: the window isn't hidden and shown again
        self.assertEqual(calls, [])
        w.set_window_option("titlebar", True)
        self.assertEqual(calls, [("frameless", False), "show"])

    def test_menu_actions_follow(self):
        w = monitor(fresh=True)
        checked = {}
        w.fullscreen_action.setChecked = lambda on: checked.__setitem__("full", on)
        w.titlebar_action.setChecked = lambda on: checked.__setitem__("title", on)
        w.showFullScreen = w.showNormal = w.show = lambda: None
        w.setWindowFlag = lambda flag, on: None
        w.set_window_option("fullscreen", True)
        w.set_window_option("titlebar", False)
        self.assertEqual(checked, {"full": True, "title": False})

    def test_dragging_only_without_a_title_bar(self):
        w = monitor(fresh=True)
        moved = []
        w.start_window_move = lambda: moved.append(True)
        w.frameless = False
        self.assertFalse(w.window_dragger.eventFilter(None, object()))
        self.assertEqual(moved, [])




class TopBarTests(unittest.TestCase):
    """v1.2.9: the PANEL selector row and its hint are gone; detaching and docking stay in three other places."""
    def test_panel_row_gone(self):
        w = monitor(fresh=True)
        self.assertFalse(hasattr(w, "panel_choice"))
        src = open(mon.__file__, encoding="utf-8").read()
        self.assertNotIn("Choose a panel, then Detach or Dock", src)

    def test_connection_row_stays(self):
        w = monitor(fresh=True)
        for name in ("link", "port", "connect_btn"):
            self.assertTrue(hasattr(w, name), name)
        self.assertTrue(hasattr(w, "detach_dock") and hasattr(w, "attach_dock") and hasattr(w, "dock_context_menu"))


if __name__ == "__main__":
    unittest.main()
