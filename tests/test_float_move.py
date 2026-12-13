# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.13c: the floating Live Transcript is moved by the window manager (GNOME on Wayland ignores a window
moving itself)."""
import unittest

from support import mon


class Event:
    def __init__(self, x=20, button=None):
        self.x, self.btn, self.accepted = x, button or mon.Qt.MouseButton.LeftButton, None

    def position(self):
        return mon.QPointF(self.x, 5)

    def button(self):
        return self.btn

    def accept(self):
        self.accepted = True

    def ignore(self):
        self.accepted = False


class Handle:
    def __init__(self, works=True):
        self.works, self.calls = works, 0

    def startSystemMove(self):
        self.calls += 1
        return self.works


class Dock:
    def __init__(self, floating, handle):
        self.floating, self.handle = floating, handle

    def isFloating(self):
        return self.floating

    def windowHandle(self):
        return self.handle


def title(dock):
    t = mon.LiveTranscriptTitle.__new__(mon.LiveTranscriptTitle)
    t.dock = dock
    t.button_at = lambda pos: None
    return t


class FloatMoveTests(unittest.TestCase):
    def test_floating_asks_the_window_manager(self):
        handle = Handle()
        e = Event()
        title(Dock(True, handle)).mousePressEvent(e)
        self.assertEqual((handle.calls, e.accepted), (1, True))

    def test_docked_leaves_it_to_the_dock(self):
        handle = Handle()
        e = Event()
        title(Dock(False, handle)).mousePressEvent(e)
        self.assertEqual((handle.calls, e.accepted), (0, False))

    def test_falls_back_when_the_window_manager_says_no(self):
        e = Event()
        title(Dock(True, Handle(works=False))).mousePressEvent(e)
        self.assertFalse(e.accepted)
        e = Event()
        title(Dock(True, None)).mousePressEvent(e)
        self.assertFalse(e.accepted)

    def test_buttons_still_buttons(self):
        handle = Handle()
        t = title(Dock(True, handle))
        t.button_at = lambda pos: "close"
        e = Event()
        t.mousePressEvent(e)
        self.assertEqual((handle.calls, e.accepted), (0, True))


if __name__ == "__main__":
    unittest.main()
