# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""Runs the real program on the real Qt, off screen, in a throw-away home folder.

Run by test_real_qt.py (it is skipped when PyQt6 isn't installed). It builds the main window,
triggers every menu command, opens every window and dialog, switches themes with them open, and
closes everything. Any Python error anywhere, including inside Qt's own event handling, fails it.
Nothing is shown on screen, no scanner is opened, nothing on the network is used, and pop-up
questions are answered automatically.
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
import traceback
from pathlib import Path

HOME = tempfile.mkdtemp(prefix="sds100-monitor-realqt-")
os.environ["HOME"] = HOME
os.environ.pop("XDG_CONFIG_HOME", None)
os.environ["QT_QPA_PLATFORM"] = os.environ.get("SDS100_TEST_PLATFORM", "offscreen")
PROGRAM = Path(os.environ.get("SDS100_MONITOR_PROGRAM", Path(__file__).resolve().parent.parent / "sds100_monitor.py"))
SKIP = re.compile(r"quit|exit|install|program keypad|keypress protocol", re.I)

errors, opened, triggered, skipped = [], [], [], []


def excepthook(kind, value, tb):
    errors.append("".join(traceback.format_exception(kind, value, tb)))


sys.excepthook = excepthook

if os.environ.get("SDS100_STUB_CHECK"):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import qt_stub  # noqa: F401  (checks this script itself without Qt)
import serial  # noqa: E402
import serial.tools.list_ports  # noqa: E402


class NoScanner:
    def __init__(self, *args, **kwargs):
        raise serial.SerialException("no scanner during tests")


serial.Serial = NoScanner
serial.tools.list_ports.comports = lambda *a, **k: []

from PyQt6.QtCore import QUrl  # noqa: E402,F401
from PyQt6.QtGui import QDesktopServices  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QDialog, QFileDialog, QInputDialog, QMessageBox,  # noqa: E402
                             QWidget)

app = QApplication.instance() or QApplication([sys.argv[0]])


def pump(ms=30):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()


answers = []
QMessageBox.question = staticmethod(lambda *a, **k: answers.append(("question", a[2:3])) or QMessageBox.StandardButton.No)
for _name in ("information", "warning", "critical"):
    setattr(QMessageBox, _name, staticmethod(lambda *a, _n=_name, **k: answers.append((_n, a[2:3])) or QMessageBox.StandardButton.Ok))
QInputDialog.getText = staticmethod(lambda *a, **k: ("", False))
QInputDialog.getInt = staticmethod(lambda *a, **k: (0, False))
QInputDialog.getItem = staticmethod(lambda *a, **k: ("", False))
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ("", ""))
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
QDesktopServices.openUrl = staticmethod(lambda url: answers.append(("openUrl", str(url))) or True)


def fake_exec(self):
    """A dialog opened with exec(): show it, let it draw, then cancel it."""
    opened.append(type(self).__name__)
    self.show()
    pump(40)
    self.reject()
    pump(10)
    return 0


QDialog.exec = fake_exec
QMessageBox.exec = lambda self: answers.append(("box", self.text()[:60])) or QMessageBox.StandardButton.No

spec = importlib.util.spec_from_file_location("sds100_monitor", PROGRAM)
mon = importlib.util.module_from_spec(spec)
sys.modules["sds100_monitor"] = mon


def expect(ok, why):
    if not ok:
        raise AssertionError(why)


STARTED = time.monotonic()


def step(label, func):
    sys.stderr.write(f"{time.monotonic() - STARTED:7.1f}s  {label}\n")    # 1.2.13: where a slow check is
    sys.stderr.flush()
    try:
        func()
    except Exception:
        errors.append(f"{label}:\n{traceback.format_exc()}")
    pump()


def menu_actions(menu, path=""):
    for action in menu.actions():
        if action.isSeparator():
            continue
        name = f"{path} → {action.text()}" if path else action.text()
        if action.menu() is not None:
            yield from menu_actions(action.menu(), name)
        else:
            yield name, action


def main():
    spec.loader.exec_module(mon)
    assert str(mon.DATA_DIR).startswith(HOME)
    from PyQt6.QtCore import QSettings
    QSettings("SDS100Monitor", "Monitor110").setValue("adsb/enabled", "false")   # not this PC's readsb
    window = mon.Monitor()
    window.show()
    pump(200)
    for name, action in list(menu_actions(window.menuBar())):
        if SKIP.search(name) or not action.isEnabled():
            skipped.append(name)
            continue
        triggered.append(name)
        step(f"menu {name}", action.trigger)
    if not os.environ.get("SDS100_STUB_CHECK"):
        def pdf_report():
            path = Path(HOME) / "report-check.pdf"
            mon.save_report_pdf(mon.daily_report_html(mon.daily_report_data("2001-01-01")), path)
            if path.read_bytes()[:5] != b"%PDF-":
                raise AssertionError("the daily report PDF was not written")
        step("save a daily report as PDF", pdf_report)
    tops = [w for w in app.topLevelWidgets()
            if w is not window and type(w).__module__ == "sds100_monitor"]     # the program's own windows
    for widget in tops:
        if isinstance(widget, QDialog):
            continue
        step(f"show {type(widget).__name__}", widget.show)
        opened.append(type(widget).__name__)
    # 1.2.12: the Live Transcript, floating, so each theme below paints it too.
    dock = window.live_transcript
    call = ["2026-12-05 14:32:05", "Greenville", "Fire", "FD Dispatch", "TGID:1201", "", "4.2", "check.mp3",
            "Engine 12 respond to 400 Main Street for a reported structure fire, smoke showing", "small.en", ""]
    step("transcript show", lambda: window.show_live_transcript(True))
    step("transcript add", lambda: dock.view.add(call))

    def transcript_paint(mode):
        step(f"{mode} transcript paint", lambda: (dock.view.grab(), dock.title.grab()))
    transcript_paint("dark")
    for group, key in (("mode", "light"), ("accent", "green"), ("size", "large"), ("mode", "night"),
                       ("mode", "dark"), ("accent", "blue"), ("size", "normal")):
        step(f"theme {group}={key}", lambda g=group, k=key: window.set_theme_option(g, k))
        if group == "mode":
            transcript_paint(key)
    # 1.2.2: the LCARS theme and its frame: drawn, measured with the real fonts, and every block clicked.
    step("theme mode=lcars", lambda: window.set_theme_option("mode", "lcars"))
    frame = window.lcars_frame
    step("lcars frame shown", lambda: expect(frame.was_active and frame.data, "the frame should show in LCARS"))
    step("lcars frame resize", lambda: window.resize(900, 420))
    pump(100)
    step("lcars frame paint", lambda: frame.grab())
    transcript_paint("lcars")
    for block in ("link", "waterfall", "screen", "analyze", "settings"):
        step(f"lcars block {block}", lambda b=block: frame.activate(b))
    pump(100)
    # 1.2.3: the other framed themes, each painted with the real fonts; scanlines only in CRT.
    for mode in ("crt_green", "crt_amber", "lcd", "neon", "punk", "radar", "field", "field_coyote", "nixie", "vintage", "aviation"):
        step(f"theme mode={mode}", lambda m=mode: window.set_theme_option("mode", m))
        pump(100)
        step(f"{mode} frame paint", lambda: frame.grab())
        step(f"{mode} scanlines", lambda m=mode: expect(frame.scanlines_shown == m.startswith("crt"),
                                                        "scanlines only in the CRT themes"))
        step(f"{mode} block hover", lambda: frame.activate("link"))
        transcript_paint(mode)
        if mode.startswith("crt"):                       # 1.2.12: the newest transcript types out
            dock.view.add(call)
            for i in range(15):
                step(f"{mode} transcript type {i}", dock.view.type_tick)
        if mode.startswith("crt"):                       # 1.2.11: the link types out, then the cursor blinks
            for i in range(30):
                step(f"{mode} type step {i}", frame.type_tick)
            step(f"{mode} typed", lambda: expect(not frame.typer.typing(), "the link should have typed out"))
            step(f"{mode} typed paint", lambda: frame.grab())
    if frame.scanlines is not None:
        step("scanlines paint", lambda: frame.scanlines.grab())
    # 1.2.14: unsure words and the AI assistant (off: the buttons say so and open Settings)
    step("ai settings page", lambda: window.open_settings("ai"))
    pump(100)
    step("ai settings changed", lambda: window.ai_settings_changed())
    dock.view.entries[-1:] and dock.view.entries[-1].update(unsure={"engine", "main"})
    transcript_paint("unsure")
    step("learned dialog", lambda: mon.LearnedDialog(window).close())        # 1.2.16
    for i in range(20):                                   # 1.2.15: enough calls to scroll
        dock.view.add(call[:7] + [f"check{i}.mp3"] + [f"Call {i}: Medic 4 en route"] + call[9:])
    step("transcript scroll back", lambda: dock.view.scroll_by(5))
    transcript_paint("scrolled")
    step("transcript wheel and bar", lambda: (dock.view.bar.setValue(dock.view.bar.maximum()), dock.view.sync_bar()))
    step("transcript to newest", lambda: dock.view.scroll_by(-dock.view.back))
    step("transcript on top + click-through", lambda: (window.set_live_transcript_option("click_through", True),
                                                       window.set_live_transcript_option("click_through", False)))
    step("transcript dock", lambda: window.attach_dock(dock))
    pump(100)
    step("transcript docked paint", lambda: dock.view.grab())
    step("transcript float", lambda: window.detach_dock(dock))
    pump(100)
    step("transcript menu", lambda: window.update_live_transcript_menu())
    step("transcript toggle", lambda: (window.show_live_transcript(), window.show_live_transcript()))
    step("transcript hide", lambda: window.show_live_transcript(False))
    step("theme mode=dark", lambda: window.set_theme_option("mode", "dark"))
    # 1.2.5: full screen and no title bar, and back.
    step("full screen", lambda: window.set_window_option("fullscreen", True))
    pump(100)
    step("no title bar", lambda: window.set_window_option("titlebar", False))
    pump(100)
    step("full screen off", lambda: window.set_window_option("fullscreen", False))
    step("title bar back", lambda: window.set_window_option("titlebar", True))
    pump(100)
    step("window shown", lambda: expect(window.isVisible(), "the window should be visible again"))
    # 1.2.6: choosing fonts, and back to the system's.
    fonts = window.__class__.__module__ and __import__(window.__class__.__module__)
    family = next((f for f, _ in fonts.font_choices()[1:]), "")
    mono = next((f for f, _ in fonts.font_choices(fixed=True)[1:]), "")
    step("choose fonts", lambda: (window.settings.setValue("font/family", family),
                                  window.settings.setValue("font/mono", mono), window.apply_fonts_now()))
    pump(100)
    step("system fonts", lambda: (window.settings.setValue("font/family", ""),
                                  window.settings.setValue("font/mono", ""), window.apply_fonts_now()))
    # 1.2.7: appearance profiles: save, switch away, load, delete.
    step("save profile", lambda: window.save_appearance_profile("Real Qt test"))
    step("switch theme", lambda: window.set_theme_option("mode", "lcd"))
    step("load profile", lambda: window.load_appearance_profile("Real Qt test"))
    step("profile menu", lambda: window.build_profile_menu())
    step("delete profile", lambda: window.delete_appearance_profile("Real Qt test"))
    step("theme mode=dark again", lambda: window.set_theme_option("mode", "dark"))
    step("lcars frame hidden", lambda: expect(not frame.was_active, "the frame should hide in Dark"))
    pump(200)
    for widget in app.topLevelWidgets():
        if widget is not window and widget.isVisible():
            step(f"close {type(widget).__name__}", widget.close)
    step("close main window", window.close)
    pump(200)


try:
    main()
except Exception:
    errors.append("main:\n" + traceback.format_exc())
print(json.dumps({"errors": errors, "triggered": len(triggered), "skipped": skipped,
                  "opened": sorted(set(opened)), "answers": len(answers)}))
sys.stdout.flush()
os._exit(1 if errors else 0)
