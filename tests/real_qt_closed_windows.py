# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.21, on the real Qt (off screen, throw-away home folder): open Settings (every page, the phone remote
and Storage included) and the Antenna Test window, close them, then have the phone remote, storage cleanup
and the antenna test report changes, as a phone connecting or a cleanup finishing would. In 1.2.20 the
phone remote's report ended the program (RuntimeError: wrapped C/C++ object of type QLabel has been
deleted). Prints OK, or the errors, and exits 0 or 1. Run by test_closed_windows.py."""
import importlib.util
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

HOME = tempfile.mkdtemp(prefix="sds100-monitor-closed-")
os.environ["HOME"] = HOME
os.environ.pop("XDG_CONFIG_HOME", None)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
PROGRAM = Path(os.environ.get("SDS100_MONITOR_PROGRAM", Path(__file__).resolve().parent.parent / "sds100_monitor.py"))
errors = []
sys.excepthook = lambda kind, value, tb: errors.append("".join(traceback.format_exception(kind, value, tb)))

import serial  # noqa: E402
import serial.tools.list_ports  # noqa: E402


class NoScanner:
    def __init__(self, *args, **kwargs):
        raise serial.SerialException("no scanner during tests")


serial.Serial = NoScanner
serial.tools.list_ports.comports = lambda *a, **k: []
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

app = QApplication.instance() or QApplication([sys.argv[0]])
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.No)
spec = importlib.util.spec_from_file_location("sds100_monitor", PROGRAM)
mon = importlib.util.module_from_spec(spec)
sys.modules["sds100_monitor"] = mon


def pump(ms=100):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()


def main():
    spec.loader.exec_module(mon)
    QSettings("SDS100Monitor", "Monitor110").setValue("adsb/enabled", "false")
    window = mon.Monitor()
    window.show()
    pump(200)
    window.open_settings("remote")
    win = window.settings_window
    for pid, _t, _p in mon.SETTINGS_PAGES:
        win.show_page(pid)
    pump()
    antenna = None
    for name in ("open_antenna_test", "show_antenna_test"):
        if hasattr(window, name):
            getattr(window, name)()
            pump()
            antenna = next((w for w in app.topLevelWidgets() if type(w).__name__ == "AntennaTestWindow"), None)
            break
    win.close()
    if antenna is not None:
        antenna.close()
    for _ in range(5):
        pump()
        app.sendPostedEvents(None, 0)
    from PyQt6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    pump()
    window.remote.changed.emit()                  # a phone connects, listens or stops
    pump()
    try:
        window.storage.finished.emit({"removed": 0, "freed": 0})   # a storage cleanup finishes
    except TypeError:
        window.storage.finished.emit(None)
    pump()
    if hasattr(window, "antenna_test") and hasattr(window.antenna_test, "snapshot_done"):
        try:
            window.antenna_test.snapshot_done.emit({})
        except TypeError:
            window.antenna_test.snapshot_done.emit(None)
        pump()
    window.close()
    pump()


try:
    main()
except Exception:
    errors.append(traceback.format_exc())
if errors:
    print("\n".join(errors))
    os._exit(1)
print("OK")
os._exit(0)
