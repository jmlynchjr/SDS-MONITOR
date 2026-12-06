# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""LCARS theme (v1.2.2): colours, readable text everywhere, and the frame around the main window."""
import ast
import re
import unittest
from pathlib import Path

from support import mon, monitor

SOURCE = Path(mon.__file__).read_text(encoding="utf-8")


def hue(hexcolour):
    import colorsys
    return colorsys.rgb_to_hls(*mon._rgb(hexcolour))[0] * 360


def pairs(text, theme):
    """(text colour, background) of every rule in a stylesheet after the theme (window background if none)."""
    out = []
    css = theme.css(text)
    blocks = re.findall(r"\{([^{}]*)\}", css) or re.findall(r"style\s*=\s*['\"](.*?)['\"]", css) or [css]
    for b in blocks:
        fg = re.search(r"(?<![-\w])color\s*:\s*(#[0-9a-fA-F]{6})", b)
        bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})", b)
        if fg:
            out.append((fg.group(1), bg.group(1) if bg else theme.colour("#171b22")))
    return out


class LcarsColours(unittest.TestCase):
    def setUp(self):
        self.t = mon.Theme("lcars")

    def tearDown(self):
        mon.THEME = mon.Theme("dark")

    def test_name_by_edition(self):
        expect = "LCARS" if mon.VERSION.endswith("personal") else "Starship console"
        self.assertEqual(mon.THEME_MODES["lcars"], expect)
        self.assertEqual(mon.Theme("lcars").mode, "lcars")

    def test_black_panels_and_warm_text(self):
        bg, fg = self.t.colour("#171b22"), self.t.colour("#e9eef5")
        self.assertLess(sum(int(bg[i:i + 2], 16) for i in (1, 3, 5)), 60)
        self.assertTrue(20 <= hue(fg) <= 45, fg)
        self.assertGreaterEqual(mon.contrast(mon._rgb(fg), mon._rgb(bg)), 7)

    def test_accents_are_not_used(self):
        self.assertEqual(mon.Theme("lcars", "blue").colour("#2167b1"), mon.Theme("lcars", "red").colour("#2167b1"))
        self.assertIn("lcars", mon.NO_ACCENT_MODES)

    def test_text_on_blocks_is_black_and_white_on_panels_is_peach(self):
        css = self.t.css("QPushButton {background:#1b8a5a; color:white;}")
        self.assertIn("color:#000000", css)
        css = self.t.css("QLabel {color:#ffffff;}")
        self.assertIn(self.t.colour("#e9eef5"), css)
        css = self.t.css("QTabBar::tab:selected { background:#245b91; }")
        self.assertIn("color:#000000", css)

    def test_plain_buttons_become_pills(self):
        css = self.t.css("QPushButton { background:#293544; border-radius:5px; padding:9px; }"
                         "QPushButton:hover { background:#3d536b; }"
                         "QPushButton:disabled { background:#202832; color:#718094; }")
        self.assertIn(mon.LCARS["periwinkle"], css)
        self.assertIn(mon.LCARS["periwinkle_hi"], css)
        self.assertIn("border-radius:11px", css)
        self.assertNotIn("border-radius:5px", css)
        disabled = css[css.index(":disabled"):]
        self.assertNotIn(mon.LCARS["periwinkle"], disabled)

    def test_status_colours_keep_their_meaning(self):
        for key, low, high in (("#52dc95", 120, 170), ("#ff6b6b", -1, 15), ("#e6a65a", 25, 50), ("#76d5f4", 180, 205)):
            self.assertTrue(low <= hue(self.t.colour(key)) <= high, key)

    def test_scanner_screen_colours_stay(self):
        for key in mon.FIXED_COLOURS:
            self.assertEqual(self.t.colour(key), key)

    def test_every_stylesheet_stays_readable(self):
        """Every rule in the program, in every framed theme: text readable in Dark stays readable (4.5:1)."""
        strings = set()
        for node in ast.walk(ast.parse(SOURCE)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                strings.add(node.value)
            elif isinstance(node, ast.JoinedStr):            # f-strings: the {…} parts are coloured buttons
                strings.add("".join(v.value if isinstance(v, ast.Constant) else "#1b8a5a" for v in node.values))
        dark = mon.Theme("dark")
        for mode in mon.FRAME_MODES:
            theme, bad = mon.Theme(mode), []
            for s in strings:
                if "color" not in s or "#" not in s or "<style>" in s or "doctype" in s.lower():
                    continue                                  # saved reports aren't themed
                for (f1, b1), (f2, b2) in zip(pairs(s, dark), pairs(s, theme)):
                    if (mon.contrast(mon._rgb(f1), mon._rgb(b1)) >= 4.5
                            and mon.contrast(mon._rgb(f2), mon._rgb(b2)) < 4.5):
                        bad.append((f2, b2, s[:80]))
            self.assertEqual(bad, [], mode)

    def test_other_modes_unchanged(self):
        self.assertEqual(mon.Theme("dark").css("QWidget{background:#171b22;}"), "QWidget{background:#171b22;}")
        self.assertEqual(mon.Theme("night").colour("#e9eef5"), mon.Theme.night(mon._rgb("#e9eef5"), "text"))


def inside(rect, w, h):
    x, y, rw, rh = rect
    return x >= 0 and y >= 0 and x + rw <= w + 0.5 and y + rh <= h + 0.5


class RetroThemes(unittest.TestCase):
    """v1.2.3: CRT (green, amber), LCD and Neon."""

    def tearDown(self):
        mon.THEME = mon.Theme("dark")

    def test_modes_and_styles(self):
        for mode, style in (("crt_green", "crt"), ("crt_amber", "crt"), ("lcd", "lcd"), ("neon", "neon"), ("punk", "punk"),
                            ("lcars", "lcars"), ("dark", None), ("night", None)):
            self.assertEqual(mon.frame_style(mode), style)
            self.assertEqual(mon.Theme(mode).mode, mode)
            self.assertEqual(mode in mon.NO_ACCENT_MODES, mode != "dark")

    def test_palette_colours_dont_clash_with_the_programs(self):
        start, end = SOURCE.index("LCARS = {"), SOURCE.index("THEME_ACCENTS = {")
        others = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", SOURCE[:start] + SOURCE[end:])}
        self.assertEqual((mon.LCARS_KEYS & others) - {"#000000"}, set())

    def test_crt_is_one_phosphor_colour_with_dim_text_dimmer(self):
        for mode, low, high in (("crt_green", 120, 150), ("crt_amber", 30, 45)):
            t = mon.Theme(mode)
            text, dim = t.colour("#e9eef5"), t.colour("#718094")
            self.assertTrue(low <= hue(text) <= high and low <= hue(dim) <= high, mode)
            self.assertGreater(mon._lum(mon._rgb(text)), mon._lum(mon._rgb(dim)))
            self.assertLess(mon._lum(mon._rgb(t.colour("#171b22"))), 0.01)
            css = t.css("QTabBar::tab:selected { background:#245b91; color:#ffffff; }")
            self.assertIn("color:#000000", css)                     # inverse video
            css = t.css("QPushButton { background:#293544; border-radius:5px; }")
            self.assertIn("border-radius:0px", css)
            self.assertIn(f"border:1px solid {mon.CRT_PALETTES[mode]['mid']}", css)

    def test_crt_is_strictly_monochrome(self):
        """v1.2.10: every colour in every stylesheet, status colours and fixed ones included, is the phosphor."""
        strings = {node.value for node in ast.walk(ast.parse(SOURCE))
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        keys = {k.lower() for x in strings for k in re.findall(r"#[0-9a-fA-F]{6}\b", x)} - mon.LCARS_KEYS
        for mode, low, high in (("crt_green", 120, 150), ("crt_amber", 30, 45)):
            t = mon.Theme(mode)
            for key in keys:
                c = t.colour(key)
                r, g, b = mon._rgb(c)
                if max(r, g, b) < 0.05:                   # black, or too dark to show a hue
                    continue
                self.assertTrue(low <= hue(c) <= high, (mode, key, c))
            for key in ("#ff6b6b", "#52dc95", "#76d5f4", "#ffb84d"):        # status: bright enough to read
                self.assertGreaterEqual(mon.contrast(mon._rgb(t.colour(key)), mon._rgb(t.colour("#171b22"))), 7, key)

    def test_crt_waterfall_is_phosphor(self):
        w = mon.WaterfallGraph()
        for mode, low, high in (("crt_green", 120, 150), ("crt_amber", 30, 45)):
            mon.THEME = mon.Theme(mode)
            w.build_lut()
            self.assertEqual(w.lut_night, mode)
            for v in (100, 200, 240):
                b, g, r, _a = w.lut[v]
                self.assertTrue(low <= hue(mon._hex(r / 255, g / 255, b / 255)) <= high, (mode, v))
        mon.THEME = mon.Theme("dark")
        w.build_lut()
        self.assertEqual(w.lut[120][:3], bytes((220, 170, 0)))                 # the colour scale again

    def test_lcd_is_light_with_dark_text_and_light_text_on_keys(self):
        t = mon.Theme("lcd")
        bg, text = t.colour("#171b22"), t.colour("#e9eef5")
        self.assertGreater(mon._lum(mon._rgb(bg)), 0.45)
        self.assertGreaterEqual(mon.contrast(mon._rgb(text), mon._rgb(bg)), 10)
        css = t.css("QPushButton {background:#1b8a5a; color:white;}")
        self.assertIn(mon.LCD["light"], css)
        for key in ("#52dc95", "#e6a65a", "#ff6b6b", "#76d5f4"):
            self.assertGreaterEqual(mon.contrast(mon._rgb(t.colour(key)), mon._rgb(mon.LCD["panel"])), 4.5, key)

    def test_neon_keeps_white_text_on_saturated_buttons(self):
        t = mon.Theme("neon")
        for key in ("#1b8a5a", "#a83232", "#2167b1", "#245b91", "#39424e"):
            self.assertGreaterEqual(mon.contrast((1, 1, 1), mon._rgb(t.colour(key))), 4.5, key)
        self.assertTrue(250 <= hue(t.colour("#171b22")) <= 275)
        css = t.css("QPushButton { background:#293544; } QPushButton { background:#1b8a5a; color:white; }")
        self.assertIn(f"border:1px solid {mon.NEON['cyan']}", css)
        self.assertIn(f"border:1px solid {mon.NEON['pink']}", css)

    def test_punk_is_a_blue_green_hud(self):
        t = mon.Theme("punk")
        for key in ("#1b8a5a", "#a83232", "#39424e"):
            self.assertGreaterEqual(mon.contrast((1, 1, 1), mon._rgb(t.colour(key))), 4.5, key)
        self.assertTrue(165 <= hue(t.colour("#171b22")) <= 195)
        self.assertTrue(130 <= hue(t.colour("#e9eef5")) <= 170)
        self.assertEqual(t.colour("#245b91"), mon.PUNK["green"])
        css = t.css("QTabBar::tab:selected { background:#245b91; color:#ffffff; }")
        self.assertIn(f"color:{mon.PUNK['dark']}", css)
        css = t.css("QPushButton { background:#293544; } QPushButton { background:#1b8a5a; color:white; }")
        self.assertIn(f"border:1px solid {mon.PUNK['cyan']}", css)
        self.assertIn(f"border:1px solid {mon.PUNK['green']}", css)

    def test_segment_font_comes_with_the_program(self):
        font = Path(mon.__file__).resolve().parent / "fonts" / "SDSSegment.ttf"
        self.assertTrue(font.exists())
        self.assertEqual(mon.FRAME_FONTS["lcd"][0], "SDS Segment")
        self.assertEqual(mon.LCD_DIGIT_FONTS[0], "SDS Segment")
        css = mon.lcars_main_css("SDS Segment", "lcd", "lcd")
        for target in ("QPushButton", "QLabel#value", "ResponsiveInfo QLabel", "QTabBar::tab"):
            self.assertIn(target, css)


class OwnFrames(unittest.TestCase):
    """v1.2.4: CRT, LCD and Neon have frames of their own, not the LCARS elbows."""

    LAYOUTS = {"crt": mon.crt_frame_layout, "lcd": mon.lcd_frame_layout, "neon": mon.neon_frame_layout,
               "punk": mon.hud_frame_layout, "radar": mon.radar_frame_layout, "field": mon.field_frame_layout,
               "nixie": mon.nixie_frame_layout, "vintage": mon.vintage_frame_layout,
               "aviation": mon.aviation_frame_layout}
    READ = ["15:17:41", "UTC 20:17", "26.332", "RX 126750"]

    def test_inside_the_window_and_clear_of_the_contents(self):
        for style, layout_of in self.LAYOUTS.items():
            for w, h, scale in ((1100, 640, 1.0), (1920, 1080, 1.3), (800, 500, 0.86)):
                layout = layout_of(w, h, scale, readout=self.READ)
                left, top, right, bottom = layout["margins"]
                self.assertEqual(layout["margins"], mon.frame_margins(style, scale))
                for s in layout["shapes"]:
                    self.assertTrue(inside(s["rect"], w, h), (style, s["kind"], s["rect"]))
                    if s["id"]:                       # clickable blocks sit in the margins
                        x, y, bw, bh = s["rect"]
                        self.assertTrue(x + bw <= left or y + bh <= top or y >= h - bottom or x >= w - right,
                                        (style, s["id"]))
                for x, y, mw, mh in layout["mask"]:  # never the middle, where the panels and separators are
                    self.assertFalse(x < w / 2 < x + mw and y < h / 2 < y + mh, style)

    def test_no_lcars_shapes(self):
        for style, layout_of in self.LAYOUTS.items():
            kinds = {s["kind"] for s in layout_of(1100, 640, readout=self.READ)["shapes"]}
            self.assertNotIn(None, kinds)
            self.assertTrue(kinds.isdisjoint({"elbow"}))
        self.assertEqual({s["kind"] for s in mon.crt_frame_layout(1100, 640)["shapes"]}, {"bezel", "line", "box"})
        self.assertEqual({s["kind"] for s in mon.lcd_frame_layout(1100, 640)["shapes"]}, {"display", "led", "key"})
        self.assertEqual({s["kind"] for s in mon.hud_frame_layout(1100, 640)["shapes"]},
                         {"circles", "tile", "chamfer", "ruler"})
        self.assertEqual({s["kind"] for s in mon.neon_frame_layout(1100, 640)["shapes"]},
                         {"sunset", "pill", "glowbox", "grid"})
        expected = {"radar": {"scope", "button", "outline"}, "field": {"plate", "screw", "lamp", "window", "toggle"},
                    "nixie": {"base", "bulb", "tube", "capsule"},
                    "vintage": {"wood", "pilot", "nameplate", "dial", "knob"},
                    "aviation": {"bezel", "annunciator", "tape", "softkey"}}
        for style, kinds in expected.items():
            self.assertEqual({s["kind"] for s in self.LAYOUTS[style](1100, 640, readout=self.READ)["shapes"]}, kinds,
                             style)

    def test_every_shortcut_when_there_is_room_and_none_squeezed(self):
        for style, layout_of in self.LAYOUTS.items():
            ids = [s["id"] for s in layout_of(1400, 900, readout=self.READ)["shapes"] if s["id"]]
            self.assertEqual(sorted(ids), sorted(b[0] for b in mon.LCARS_SIDE_BLOCKS), style)
        narrow = [s["id"] for s in mon.crt_frame_layout(330, 600)["shapes"] if s["id"]]
        self.assertNotIn("analyze", narrow)
        short = mon.hud_frame_layout(900, 260, 1.3)
        tiles = [s for s in short["shapes"] if s["kind"] == "tile"]
        m = mon.hud_metrics(1.3)
        self.assertTrue(tiles and all(t["rect"][3] == m["tile_h"] for t in tiles))
        self.assertLess(len(tiles), 5)

    def test_link_shows_its_state(self):
        for style, layout_of in self.LAYOUTS.items():
            for state in ("OFFLINE", "ONLINE", "RECEIVING"):
                link = [s for s in layout_of(1200, 700, link=state)["shapes"] if s["id"] == "link"][0]
                self.assertIn(state, link["label"], style)
        tile = [s for s in mon.hud_frame_layout(1200, 700, link="OFFLINE")["shapes"] if s["id"] == "link"][0]
        self.assertEqual(tile["colour"], "red")

    def test_readout_fits(self):
        for style, layout_of in self.LAYOUTS.items():
            for w in (1400, 700, 420):
                for t in layout_of(w, 600, readout=self.READ)["texts"]:
                    self.assertTrue(inside(t["rect"], w, 600), (style, w, t["text"]))


class RetroFrames(unittest.TestCase):
    """v1.2.8: Radar, Field radio, Nixie, Vintage receiver, Glass cockpit."""

    def tearDown(self):
        mon.THEME = mon.Theme("dark")

    def test_names_and_styles(self):
        for mode in ("radar", "field", "nixie", "vintage", "aviation"):
            self.assertIn(mode, mon.FRAME_MODES)
            self.assertEqual(mon.frame_style(mode), mode)
            self.assertIn(mode, mon.FRAME_FONTS)
        self.assertEqual(mon.THEME_MODES["aviation"], "Glass cockpit")

    def test_vintage_is_light_and_the_others_dark(self):
        for mode in ("radar", "field", "field_coyote", "nixie", "aviation"):
            self.assertLess(mon._lum(mon._rgb(mon.Theme(mode).colour("#171b22"))), 0.05, mode)
        self.assertGreater(mon._lum(mon._rgb(mon.Theme("vintage").colour("#171b22"))), 0.6)

    def test_status_colours_keep_their_hue(self):
        for mode in ("radar", "field", "field_coyote", "nixie", "vintage", "aviation"):
            t = mon.Theme(mode)
            for key, low, high in (("#52dc95", 120, 170), ("#ff6b6b", -1, 15), ("#76d5f4", 180, 205)):
                h = hue(t.colour(key))
                self.assertTrue(low <= h <= high or (low < 0 and h >= 345), (mode, key, t.colour(key)))

    def test_field_coyote(self):
        """v1.2.10: the field radio in coyote brown: same frame, its own colours, both names say which."""
        self.assertEqual(mon.frame_style("field_coyote"), "field")
        self.assertEqual(mon.THEME_MODES["field"], "Field radio (olive)")
        self.assertEqual(mon.THEME_MODES["field_coyote"], "Field radio (coyote)")
        self.assertIs(mon.field_palette("field"), mon.FIELD)
        self.assertIs(mon.field_palette("field_coyote"), mon.FIELD_COYOTE)
        self.assertEqual(set(mon.FIELD), set(mon.FIELD_COYOTE))
        olive, coyote = mon.Theme("field"), mon.Theme("field_coyote")
        surface = coyote.colour("#171b22")
        self.assertNotEqual(olive.colour("#171b22"), surface)
        self.assertLess(hue(surface), 45)                      # brown, not olive
        self.assertGreater(hue(olive.colour("#171b22")), 55)
        c = mon.FIELD_COYOTE
        for fg, bg in ((c["khaki"], c["plate"]), (c["khaki"], c["edge"]), (c["amber"], c["window"]),
                       (c["black"], c["amber"])):
            self.assertGreaterEqual(mon.contrast(mon._rgb(fg), mon._rgb(bg)), 4.5, (fg, bg))
        css = mon.lcars_main_css(None, "field", "field_coyote")
        self.assertIn(c["edge"], css)
        self.assertNotIn(mon.FIELD["edge"], css)
        self.assertEqual(coyote.block_rules()["on_fill_keys"], {c["amber"]})

    def test_vintage_dial_scale(self):
        self.assertEqual(mon.dial_position(25, 0, 100), 0)
        self.assertAlmostEqual(mon.dial_position(1300, 0, 100), 100)
        self.assertGreater(mon.dial_position(162.475, 0, 100), mon.dial_position(100, 0, 100))
        self.assertIsNone(mon.dial_position(10, 0, 100))
        self.assertIsNone(mon.dial_position(None, 0, 100))
        dial = [s for s in mon.vintage_frame_layout(1200, 700, values={"freq": 154.43})["shapes"]
                if s["kind"] == "dial"][0]
        self.assertEqual(dial["value"], 154.43)

    def test_cockpit_tape_and_values(self):
        tape = [s for s in mon.aviation_frame_layout(1200, 700, values={"rssi": -71.0})["shapes"]
                if s["kind"] == "tape"][0]
        self.assertEqual(tape["value"], -71.0)
        w = monitor(fresh=True)

        class Field:
            def __init__(self, t):
                self.t = t

            def text(self):
                return self.t
        w.fields = {"Frequency": Field("162.475000MHz"), "RSSI": Field("-999")}
        self.assertEqual(w.lcars_frame.frame_values(), {"freq": 162.475, "rssi": None})
        w.fields = {"Frequency": Field(""), "RSSI": Field("-71 dBm")}
        self.assertEqual(w.lcars_frame.frame_values(), {"freq": None, "rssi": -71.0})

    def test_radar_sweep_only_in_radar(self):
        w = monitor(fresh=True)
        frame = w.lcars_frame
        started = []
        frame.sweep_timer.start = lambda: started.append("start")
        frame.sweep_timer.stop = lambda: started.append("stop")
        w.set_theme_option("mode", "radar")
        w.set_theme_option("mode", "nixie")
        self.assertEqual(started[:2], ["start", "stop"])
        before = frame.sweep
        frame.sweep_tick()
        self.assertNotEqual(frame.sweep, before)


class LcarsFrameLayout(unittest.TestCase):
    def blocks(self, layout):
        return [s for s in layout["shapes"] if s["id"] in dict((b[0], 1) for b in mon.LCARS_SIDE_BLOCKS)]

    def test_everything_inside_the_window_and_margins(self):
        for w, h, scale in ((1100, 640, 1.0), (1920, 1080, 1.3), (800, 500, 0.86)):
            layout = mon.lcars_frame_layout(w, h, scale, readout=["12:00:00", "UTC 17:00"])
            left, top, right, bottom = layout["margins"]
            m = mon.lcars_metrics(scale)
            for s in layout["shapes"]:
                self.assertTrue(inside(s["rect"], w, h), (w, h, s["rect"]))
            for s in self.blocks(layout):          # the side blocks stay left of the window's contents
                self.assertLessEqual(s["rect"][0] + s["rect"][2], left)
            self.assertGreaterEqual(left, m["edge"] + m["side"])
            self.assertGreaterEqual(top, m["edge"] + m["top_bar"])
            self.assertGreaterEqual(bottom, m["edge"] + m["bottom_bar"])

    def test_blocks_full_size_and_apart(self):
        layout = mon.lcars_frame_layout(1100, 700)
        blocks = self.blocks(layout)
        self.assertEqual([b["id"] for b in blocks], [b[0] for b in mon.LCARS_SIDE_BLOCKS])
        m = mon.lcars_metrics(1.0)
        for a, b in zip(blocks, blocks[1:]):
            self.assertEqual(a["rect"][3], m["block"])
            self.assertGreaterEqual(b["rect"][1], a["rect"][1] + a["rect"][3] + m["gap"])

    def test_short_window_drops_blocks_instead_of_squeezing(self):
        m = mon.lcars_metrics(1.3)
        for h in (520, 420, 330, 260, 200):
            layout = mon.lcars_frame_layout(900, h, 1.3, readout=["a", "b", "c", "d"])
            blocks = self.blocks(layout)
            for b in blocks:
                self.assertEqual(b["rect"][3], m["block"])
            top = m["edge"] + m["top_elbow"]
            bottom = h - m["edge"] - m["bottom_elbow"]
            for b in blocks:
                self.assertGreaterEqual(b["rect"][1], top)
                self.assertLessEqual(b["rect"][1] + b["rect"][3], bottom)
        ids = [b["id"] for b in self.blocks(mon.lcars_frame_layout(900, 330, 1.3))]
        self.assertNotIn("analyze", ids)
        self.assertIn("link", ids)

    def test_readout_lines_fit_their_block(self):
        layout = mon.lcars_frame_layout(1000, 600, readout=["12:00:00", "UTC 17:00", "26.332", "RX 9"])
        filler = [s for s in layout["shapes"] if s["id"] == "readout"][0]
        fx, fy, fw, fh = filler["rect"]
        lines = [t for t in layout["texts"] if t["colour"] == "black"]
        self.assertEqual(len(lines), 4)
        for t in lines:
            x, y, w, h = t["rect"]
            self.assertTrue(fx <= x and fy <= y and x + w <= fx + fw and y + h <= fy + fh)

    def test_narrow_window_leaves_the_title_out(self):
        wide = mon.lcars_frame_layout(1200, 600)
        narrow = mon.lcars_frame_layout(420, 600)
        self.assertTrue(any(t["text"] == "SDS100 MONITOR" for t in wide["texts"]))
        self.assertFalse(any(t["text"] == "SDS100 MONITOR" for t in narrow["texts"]))

    def test_link_block(self):
        for state, colour in (("OFFLINE", "red"), ("ONLINE", "orange"), ("RECEIVING", "gold")):
            link = [s for s in mon.lcars_frame_layout(1000, 600, link=state)["shapes"] if s["id"] == "link"][0]
            self.assertEqual((link["label"], link["colour"]), (state, colour))

    def test_mask_covers_only_the_frame(self):
        layout = mon.lcars_frame_layout(1100, 640)
        left, top, right, bottom = layout["margins"]
        m = mon.lcars_metrics(1.0)
        # The middle of the window (where docks and their separators are) is never in the mask.
        for x, y, w, h in layout["mask"]:
            self.assertFalse(x < 600 < x + w and y < 320 < y + h)
            self.assertTrue(x + w <= left + m["inner"] + 2 or y + h <= top + m["inner"] + 2
                            or y >= 640 - bottom - m["inner"] - 2, (x, y, w, h))


class TerminalLink(unittest.TestCase):
    """v1.2.11: the CRT frame's link types out like terminal output, with a block cursor."""
    def test_types_one_character_per_step_with_a_solid_cursor(self):
        t = mon.TerminalTyper()
        self.assertTrue(t.set_text("[ONLINE]"))
        self.assertEqual(t.visible(), "")
        seen = []
        while t.typing():
            self.assertTrue(t.cursor_on())                 # solid while typing
            self.assertTrue(t.step())
            seen.append(t.visible())
        self.assertEqual(seen, ["[", "[O", "[ON", "[ONL", "[ONLI", "[ONLIN", "[ONLINE", "[ONLINE]"])

    def test_cursor_blinks_after(self):
        t = mon.TerminalTyper()
        t.set_text("[OFFLINE]")
        while t.typing():
            t.step()
        states, redraws = [], 0
        for _ in range(4 * t.BLINK_STEPS):
            redraws += t.step()
            states.append(t.cursor_on())
        self.assertEqual(redraws, 4)                       # only when the cursor changes
        self.assertIn(True, states)
        self.assertIn(False, states)
        self.assertEqual(t.visible(), "[OFFLINE]")

    def test_new_state_types_again_same_state_does_not(self):
        t = mon.TerminalTyper()
        t.set_text("[ONLINE]")
        for _ in range(20):
            t.step()
        self.assertFalse(t.set_text("[ONLINE]"))
        self.assertEqual(t.visible(), "[ONLINE]")
        self.assertTrue(t.set_text("[RECEIVING]"))
        self.assertEqual(t.visible(), "")

    def test_box_has_room_for_the_cursor(self):
        width = lambda text, px: 10 * len(text)
        link = next(s for s in mon.crt_frame_layout(1100, 640, link="RECEIVING", text_width=width)["shapes"]
                    if s["id"] == "link")
        self.assertGreaterEqual(link["rect"][2], width("[RECEIVING]M", 0) + 14)

    def test_frame_types_in_crt_only(self):
        w = monitor(fresh=True)
        frame = w.lcars_frame
        try:
            w.set_theme_option("mode", "crt_amber")
            self.assertEqual(frame.typer.text, "[OFFLINE]")
            self.assertEqual(frame.typer.visible(), "")         # typed out afresh
            w.set_theme_option("mode", "lcd")
            before = (frame.typer.text, frame.typer.shown)
            frame.type_tick()                                    # does nothing outside CRT
            self.assertEqual((frame.typer.text, frame.typer.shown), before)
        finally:
            w.set_theme_option("mode", "dark")


class LcarsFrameWidget(unittest.TestCase):
    def tearDown(self):
        mon.THEME = mon.Theme("dark")

    def test_switching_on_and_off(self):
        w = monitor(fresh=True)
        frame = w.lcars_frame
        mon.THEME = mon.Theme("lcars")
        frame.sync()
        self.assertTrue(frame.was_active)
        self.assertIsNotNone(frame.data)
        mon.THEME = mon.Theme("dark")
        frame.sync()
        self.assertFalse(frame.was_active)

    def test_every_framed_theme_and_scanlines(self):
        w = monitor(fresh=True)
        frame = w.lcars_frame
        for mode, look in (("crt_green", "crt"), ("crt_amber", "crt"), ("lcd", "lcd"), ("neon", "neon"), ("punk", "punk"),
                           ("radar", "radar"), ("field", "field"), ("field_coyote", "field"), ("nixie", "nixie"), ("vintage", "vintage"),
                           ("aviation", "aviation"),
                           ("lcars", "lcars")):
            w.set_theme_option("mode", mode)
            self.assertTrue(frame.was_active, mode)
            self.assertEqual(frame.look, look)
            self.assertEqual(frame.scanlines is not None and frame.scanlines_shown, look == "crt", mode)
        w.set_theme_option("mode", "crt_green")
        w.settings.setValue("theme/scanlines", "false")
        frame.sync_scanlines()
        self.assertFalse(frame.scanlines_shown)
        w.set_theme_option("mode", "dark")
        self.assertFalse(frame.was_active or frame.scanlines_shown)

    def test_theme_menu_switches_the_frame(self):
        w = monitor(fresh=True)
        w.set_theme_option("mode", "lcars")
        self.assertTrue(w.lcars_frame.was_active)
        w.set_theme_option("mode", "light")
        self.assertFalse(w.lcars_frame.was_active)

    def test_link_state_and_readout(self):
        w = monitor(fresh=True)
        w.connected = False
        self.assertEqual(w.lcars_frame.link_state(), "OFFLINE")
        lines = w.lcars_frame.readout()
        self.assertRegex(lines[0], r"^\d\d:\d\d:\d\d$")
        self.assertTrue(lines[1].startswith("UTC "))

    def test_blocks_open_their_windows(self):
        w = monitor(fresh=True)
        calls = []
        w.open_waterfall_window = lambda: calls.append("waterfall")
        w.open_analyze = lambda mode=None: calls.append("analyze")
        w.open_settings = lambda page=None: calls.append("settings")
        w.screen_mirror.open = lambda: calls.append("screen")
        for id_ in ("waterfall", "screen", "analyze", "settings", "link"):
            w.lcars_frame.activate(id_)
        self.assertEqual(calls, ["waterfall", "screen", "analyze", "settings"])


if __name__ == "__main__":
    unittest.main()
