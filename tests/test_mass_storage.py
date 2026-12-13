# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.22: Modes → Mass Storage Mode… sends MSM,<seconds> (tested by hand on an SDS100, firmware 1.26.01:
no reply, Mass Storage at once, Serial Port mode again after the time) and reconnects afterwards."""
import unittest

from support import mon, monitor


class FakeThread:
    def __init__(self):
        self.sent, self.stopped, self.running = [], False, True

    def isRunning(self):
        return self.running

    def send_command(self, command):
        self.sent.append(command)

    def stop(self):
        self.stopped, self.running = True, False


def connected_monitor():
    m = monitor(fresh=True)
    m.thread, m.connected, m.current_link = FakeThread(), True, "usb"
    m.had_connection = True
    starts, m.scheduled = [], []
    m.start_connection = lambda auto=False: starts.append(auto)
    m.schedule_reconnect = lambda: m.scheduled.append(1)
    return m, starts


class CommandTests(unittest.TestCase):
    def test_command(self):
        self.assertEqual(mon.msm_command(10), "MSM,600")
        self.assertEqual(mon.msm_command(0), "MSM,0")
        self.assertEqual(mon.msm_command(1), "MSM,60")
        self.assertEqual(mon.msm_command(999), f"MSM,{mon.MSM_MAX_MINUTES * 60}")
        self.assertEqual(mon.msm_command(-5), "MSM,0")


class MonitorTests(unittest.TestCase):
    def test_sends_msm_then_closes_without_reconnecting(self):
        m, starts = connected_monitor()
        thread = m.thread
        self.assertTrue(m.mass_storage_mode(minutes=5))
        self.assertEqual(thread.sent, ["MSM,300"])
        self.assertTrue(thread.stopped)
        self.assertTrue(m.msm_active and m.user_stopped)
        self.assertIn("MASS STORAGE", m.status.text())
        m.auto_reconnect_box.setChecked(True)
        m.connection_message("ERROR: device disconnected")     # the port goes away: no error box
        m.connection_message("DISCONNECTED")
        self.assertEqual(m.scheduled, [])
        self.assertIn("MASS STORAGE", m.status.text())
        self.assertEqual(starts, [])

    def test_reconnects_when_the_time_is_up_even_with_auto_reconnect_off(self):
        m, starts = connected_monitor()
        m.auto_reconnect_box.setChecked(False)
        m.mass_storage_mode(minutes=1)
        m.connection_message("DISCONNECTED")
        m.mass_storage_over()
        self.assertEqual(starts, [True])
        self.assertFalse(m.msm_active)
        self.assertEqual(m.msm_returning, mon.MSM_RETURN_TRIES)
        m.user_stopped = False
        m.connection_message("ERROR: no such port")               # still restarting
        m.connection_message("DISCONNECTED")
        self.assertEqual(m.scheduled, [1])
        self.assertEqual(m.msm_returning, mon.MSM_RETURN_TRIES - 1)
        m.connection_message("CONNECTED")
        self.assertEqual(m.msm_returning, 0)

    def test_until_restarted_waits_for_connect(self):
        m, starts = connected_monitor()
        m.mass_storage_mode(minutes=0)
        self.assertEqual(m.thread.sent if hasattr(m.thread, "sent") else None, ["MSM,0"])
        self.assertIsNone(m.msm_back_at)
        self.assertIn("switched off and on", m.status.text())
        m.connection_message("DISCONNECTED")
        m.thread = None
        m.toggle()                                                 # CONNECT
        self.assertFalse(m.msm_active)
        self.assertEqual(starts, [False])

    def test_needs_a_usb_connection(self):
        m = monitor(fresh=True)
        m.connected, m.thread = False, None
        answers = []
        mon.QMessageBox.information = staticmethod(lambda *a, **k: answers.append(a[2]))
        self.assertFalse(m.mass_storage_mode(minutes=5))
        m.thread, m.connected, m.current_link = FakeThread(), True, "lan"
        self.assertFalse(m.mass_storage_mode(minutes=5))
        self.assertEqual(m.thread.sent, [])
        self.assertIn("USB cable", answers[-1])

    def test_cancelled(self):
        m, _ = connected_monitor()
        m.ask_mass_storage = lambda: None
        self.assertFalse(m.mass_storage_mode())
        self.assertEqual(m.thread.sent, [])
        self.assertFalse(m.msm_active)


class ManagerLinkTests(unittest.TestCase):
    """SDS-Manager 0.1.46 asks the Monitor to switch the scanner when the Monitor holds the serial port."""

    def test_switches_when_connected(self):
        m, _ = connected_monitor()
        self.assertEqual(mon.link_reply(m, '{"action": "mass_storage", "seconds": 300}'), "ok")
        self.assertEqual(m.thread.sent, ["MSM,300"])
        self.assertEqual(mon.link_reply(m, '{"action": "mass_storage", "seconds": 300}'), "ok")   # already
        self.assertEqual(m.thread.sent, ["MSM,300"])

    def test_not_connected_or_network(self):
        m = monitor(fresh=True)
        m.connected, m.thread = False, None
        self.assertEqual(mon.link_reply(m, '{"action": "mass_storage", "seconds": 60}'), "not-connected")
        m.thread, m.connected, m.current_link = FakeThread(), True, "lan"
        self.assertEqual(mon.link_reply(m, '{"action": "mass_storage", "seconds": 60}'), "not-connected")
        self.assertEqual(m.thread.sent, [])

    def test_anything_else_is_ignored(self):
        m, _ = connected_monitor()
        for line in ("", "not json", "[]", '{"action": "key", "key": "M"}', '{"action": "mass_storage", "seconds": "x"}'):
            self.assertEqual(mon.link_reply(m, line), "ignored", line)
        self.assertEqual(m.thread.sent, [])

    def test_seconds_are_limited(self):
        m, _ = connected_monitor()
        mon.link_reply(m, '{"action": "mass_storage", "seconds": 999999}')
        self.assertEqual(m.thread.sent, [f"MSM,{mon.MSM_MAX_MINUTES * 60}"])
        self.assertEqual(mon.msm_command(seconds=45), "MSM,45")

    def test_server_name_matches_the_manager(self):
        import os
        self.assertEqual(mon.MONITOR_LINK_SERVER, f"sds100-monitor-{os.getuid()}")


if __name__ == "__main__":
    unittest.main()
