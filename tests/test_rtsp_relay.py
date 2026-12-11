# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.20: Stream in Settings → PC audio capture takes a full rtsp:// address (a MediaMTX relay, any port)."""
import unittest

from support import mon, monitor


class FullAddressTests(unittest.TestCase):
    def test_full_address_is_used_as_it_is(self):
        url = "rtsp://192.168.0.2:8554/sds200"
        self.assertEqual(mon.rtsp_url("192.168.0.83", url), url)
        self.assertEqual(mon.rtsp_url("", " " + url + " "), url)           # no scanner address needed
        self.assertEqual(mon.rtsp_url("", "RTSP://relay.lan/sds200"), "RTSP://relay.lan/sds200")
        with self.assertRaises(ValueError):
            mon.rtsp_url("", "rtsp://")

    def test_a_name_still_goes_to_the_scanner(self):
        self.assertEqual(mon.rtsp_url("192.168.0.83"), "rtsp://192.168.0.83:554/au:scanner.au")
        self.assertEqual(mon.rtsp_url("192.168.0.83", "sds200"), "rtsp://192.168.0.83:554/sds200")

    def test_host_and_port(self):
        for url, host, port in (("rtsp://192.168.0.2:8554/sds200", "192.168.0.2", 8554),
                                ("rtsp://192.168.0.83:554/au:scanner.au", "192.168.0.83", 554),
                                ("rtsp://relay.lan/x", "relay.lan", 554),
                                ("rtsp://user:pw@10.0.0.5:8554/a", "10.0.0.5", 8554),
                                ("rtsp://[fd00::5]:8554/a", "fd00::5", 8554)):
            self.assertEqual((mon.stream_host(url), mon.stream_port_of(url)), (host, port), url)

    def test_messages_name_the_relay_not_the_scanner(self):
        kind, text = mon.stream_failure("Connection refused", "192.168.0.2", "tcp", 8554)
        self.assertEqual(kind, "refused")
        self.assertIn("RTSP server at 192.168.0.2:8554", text)
        self.assertNotIn("switch the scanner off", text)
        kind, text = mon.stream_failure("Connection refused", "192.168.0.83", "tcp", 554)
        self.assertIn("SDS200 at 192.168.0.83", text)
        self.assertIn("port 554", text)
        kind, text = mon.stream_failure("method DESCRIBE failed: 404 Not Found", "192.168.0.2", "tcp", 8554)
        self.assertEqual(kind, "not_found")
        self.assertNotIn(mon.SCANNER_RTSP_PATH, text)
        # A relay answering 400 isn't the SDS200's quirk: don't switch to the built-in client.
        self.assertEqual(mon.stream_failure("400 Bad Request", "192.168.0.2", "tcp", 8554)[0], "bad_request")
        self.assertEqual(mon.stream_failure("400 Bad Request", "192.168.0.83", "tcp")[0], "tcp")

    def test_network_audio_input_uses_the_relay(self):
        m = monitor(fresh=True)
        started = []
        m.audio = type("Capture", (), {"stream_path": "rtsp://192.168.0.2:8554/sds200", "bitrate": "48k",
                                       "start_stream": staticmethod(lambda url: started.append(url) or True)})()
        m.lan_address = lambda: ""                                    # no SDS200 address typed
        m.start_network_audio()
        self.assertEqual(started, ["rtsp://192.168.0.2:8554/sds200"])
        m.audio.stream_path = "au:scanner.au"
        m.lan_address = lambda: "192.168.0.83"
        m.start_network_audio()
        self.assertEqual(started[-1], "rtsp://192.168.0.83:554/au:scanner.au")


if __name__ == "__main__":
    unittest.main()
