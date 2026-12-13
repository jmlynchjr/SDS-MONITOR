# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.21: a closed window's handlers don't run (the phone remote's status after Settings was closed crashed
the Monitor), and an error in a handler is logged instead of ending the program."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import mon


class ClosedWindowTests(unittest.TestCase):
    def test_on_the_real_qt(self):
        """Settings and Antenna Test closed, then the phone remote, storage cleanup and antenna test report."""
        probe = subprocess.run([sys.executable, "-c", "import PyQt6.QtWidgets, serial"], capture_output=True)
        if probe.returncode:
            self.skipTest("PyQt6 or pyserial isn't installed")
        here = Path(__file__).resolve().parent
        r = subprocess.run([sys.executable, str(here / "real_qt_closed_windows.py")], capture_output=True,
                           text=True, timeout=300, env=dict(os.environ, SDS100_MONITOR_PROGRAM=mon.__file__))
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])
        self.assertIn("OK", r.stdout)

    def test_is_deleted_only_for_real_qt_objects(self):
        self.assertFalse(mon.is_deleted("a string"))
        self.assertFalse(mon.is_deleted(None))

    def test_source_has_no_lambda_on_long_lived_signals(self):
        source = Path(mon.__file__).read_text(encoding="utf-8")
        for bad in ("r.changed.connect(refresh)", "monitor.storage.finished.connect(lambda",
                    "self.tester.snapshot_done.connect(lambda"):
            self.assertNotIn(bad, source)
        self.assertGreaterEqual(source.count("connect_while_alive("), 4)  # the helper and its uses


class ErrorLogTests(unittest.TestCase):
    def test_errors_are_logged_and_the_program_goes_on(self):
        old = sys.excepthook
        self.addCleanup(setattr, sys, "excepthook", old)
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "errors.log"
            hook = mon.install_error_log(log, version="test")
            self.assertIs(sys.excepthook, hook)
            try:
                raise RuntimeError("wrapped C/C++ object of type QLabel has been deleted")
            except RuntimeError:
                stderr, sys.stderr = sys.stderr, open("/dev/null", "w")
                try:
                    hook(*sys.exc_info())
                finally:
                    sys.stderr.close()
                    sys.stderr = stderr
            text = log.read_text()
            self.assertIn("SDS100 Monitor test", text)
            self.assertIn("has been deleted", text)
            self.assertIn("Traceback", text)

    def test_the_program_installs_it(self):
        source = Path(mon.__file__).read_text(encoding="utf-8")
        self.assertIn("    install_error_log()", source)


if __name__ == "__main__":
    unittest.main()
