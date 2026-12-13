# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""26.12.12b: GQRX 2.17 crashes when Remote control is turned off while a client is connected, so the Monitor
connects for each reading and hangs up straight after, instead of holding the connection open."""
import threading
import time
import unittest

from support import monitor
from test_gqrx import FakeGqrx, Handler


class TimedHandler(Handler):
    def handle(self):
        start = time.monotonic()
        self.server.open_now += 1
        try:
            super().handle()
        finally:
            self.server.open_now -= 1
            self.server.held.append(time.monotonic() - start)


class TimedGqrx(FakeGqrx):
    def __init__(self):
        super().__init__()
        self.RequestHandlerClass = TimedHandler
        self.held, self.open_now, self.idle_checks = [], 0, []


class HangUpTests(unittest.TestCase):
    def test_no_connection_held_between_readings(self):
        server = TimedGqrx()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        w = monitor(fresh=True)
        for key, value in (("enabled", "true"), ("port", str(server.server_address[1])), ("audio", "false"),
                           ("poll_ms", "200")):
            w.settings.setValue(f"gqrx/{key}", value)
        r = w.gqrx
        readings = []
        r.state = type("S", (), {"emit": lambda _s, rd: readings.append(rd)})()
        r.finished = type("S", (), {"emit": lambda _s, rec: None})()
        try:
            r.start()
            end = time.monotonic() + 1.5
            while time.monotonic() < end:              # like clicking Remote control at a random moment
                server.idle_checks.append(server.open_now)
                time.sleep(0.013)
        finally:
            r.running = False
            r.thread.join(timeout=3)
            server.shutdown()
            server.server_close()
        good = [rd for rd in readings if "hz" in rd]
        self.assertGreaterEqual(len(good), 4)
        self.assertGreaterEqual(len(server.held), len(good) - 1)       # one connection a reading
        self.assertLess(max(server.held), 0.15)                       # each over in well under a poll
        busy = sum(1 for n in server.idle_checks if n) / len(server.idle_checks)
        self.assertLess(busy, 0.25, f"connected {busy:.0%} of the time")

    def test_commands_still_reach_gqrx(self):
        server = TimedGqrx()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        w = monitor(fresh=True)
        for key, value in (("enabled", "true"), ("port", str(server.server_address[1])), ("audio", "false"),
                           ("poll_ms", "100")):
            w.settings.setValue(f"gqrx/{key}", value)
        r = w.gqrx
        r.state = type("S", (), {"emit": lambda _s, rd: None})()
        r.note = type("S", (), {"emit": lambda _s, text: None})()
        try:
            r.start()
            time.sleep(0.2)
            r.tune(154.43, "FM")
            for _ in range(30):
                if server.hz == 154430000:
                    break
                time.sleep(0.05)
        finally:
            r.running = False
            r.thread.join(timeout=3)
            server.shutdown()
            server.server_close()
        self.assertEqual((server.hz, server.mode), (154430000, "FM"))


if __name__ == "__main__":
    unittest.main()
