# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE in the program folder.
"""1.2.14: unsure words, and the AI assistant (Ollama or Claude): requests, prompts, storage, the windows."""
import time
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from support import mon, monitor

SOURCE = Path(mon.__file__).read_text(encoding="utf-8")


class Store:
    def __init__(self, **values):
        self.values = {"ai/" + k: v for k, v in values.items()}

    def value(self, key, default=None):
        return self.values.get(key, default)


def opts(**over):
    o = dict(mon.AI_DEFAULTS)
    o.update(over)
    return o


class Options(unittest.TestCase):
    def test_defaults_off(self):
        o = mon.ai_options(Store())
        self.assertEqual(o["backend"], "off")
        self.assertTrue(o["unsure"])
        self.assertEqual(o["unsure_below"], 50)

    def test_text_from_the_settings_file_and_limits(self):
        s = Store(backend="nonsense", unsure="false", unsure_below="200", timeout="1", daily="true")
        self.assertEqual(mon.ai_option(s, "backend"), "off")
        self.assertIs(mon.ai_option(s, "unsure"), False)
        self.assertEqual(mon.ai_option(s, "unsure_below"), 95)
        self.assertEqual(mon.ai_option(s, "timeout"), 20)
        self.assertIs(mon.ai_option(s, "daily"), True)

    def test_settings_page_and_password_field(self):
        self.assertIn(("ai", "AI assistant", "transcription"), mon.SETTINGS_PAGES)
        self.assertIn("EchoMode.Password", SOURCE)


class Requests(unittest.TestCase):
    def test_ollama(self):
        seen = {}

        def post(url, body, headers, timeout):
            seen.update(url=url, body=body, timeout=timeout)
            return {"message": {"content": "**Engine 12** responded."}}
        text = mon.ai_request(opts(backend="ollama"), "sys", "prompt", post=post)
        self.assertEqual(text, "Engine 12 responded.")
        self.assertEqual(seen["url"], "http://127.0.0.1:11434/api/chat")
        self.assertEqual(seen["body"]["model"], "llama3.2:3b")
        self.assertFalse(seen["body"]["stream"])
        self.assertEqual([m["role"] for m in seen["body"]["messages"]], ["system", "user"])

    def test_ollama_not_running_or_model_missing(self):
        def down(*a):
            raise mon.AiError("no answer from 127.0.0.1:11434 (refused)")
        with self.assertRaises(mon.AiError) as ctx:
            mon.ai_request(opts(backend="ollama"), "s", "p", post=down)
        self.assertIn("isn't running", str(ctx.exception))

        def missing(*a):
            raise mon.AiError("404 model 'llama3.2:3b' not found")
        with self.assertRaises(mon.AiError) as ctx:
            mon.ai_request(opts(backend="ollama"), "s", "p", post=missing)
        self.assertIn("DOWNLOAD MODEL", str(ctx.exception))

    def test_claude(self):
        seen = {}

        def post(url, body, headers, timeout):
            seen.update(url=url, body=body, headers=headers)
            return {"content": [{"type": "text", "text": "Here is the summary: A fire on Main St."}]}
        text = mon.ai_request(opts(backend="claude", claude_key="sk-test"), "sys", "prompt", post=post)
        self.assertEqual(text, "A fire on Main St.")
        self.assertEqual(seen["url"], mon.CLAUDE_URL)
        self.assertEqual(seen["headers"]["x-api-key"], "sk-test")
        self.assertIn("anthropic-version", seen["headers"])
        self.assertEqual(seen["body"]["system"], "sys")

    def test_claude_needs_a_key_and_off_refuses(self):
        with self.assertRaises(mon.AiError):
            mon.ai_request(opts(backend="claude"), "s", "p", post=lambda *a: {})
        with self.assertRaises(mon.AiError):
            mon.ai_request(opts(), "s", "p", post=lambda *a: {})

    def test_empty_answer(self):
        with self.assertRaises(mon.AiError):
            mon.ai_request(opts(backend="ollama"), "s", "p", post=lambda *a: {"message": {"content": "  "}})

    def test_models_and_pull(self):
        names = mon.ollama_models("http://x", get=lambda *a: {"models": [{"name": "llama3.2:3b"}]})
        self.assertTrue(mon.ollama_has(names, "llama3.2:3b"))
        self.assertTrue(mon.ollama_has(["llama3.2:latest"], "llama3.2"))
        self.assertFalse(mon.ollama_has(names, "qwen2.5:3b"))
        self.assertTrue(mon.ollama_pull("http://x", "m", post=lambda *a: {"status": "success"}))
        with self.assertRaises(mon.AiError):
            mon.ollama_pull("http://x", "m", post=lambda *a: {"status": "pulling manifest"})

    def test_cleaning(self):
        self.assertEqual(mon.clean_ai_text('"Engine 12 on scene."'), "Engine 12 on scene.")
        self.assertEqual(mon.clean_ai_text("<think>hmm</think>## Summary\nA call."), "Summary\nA call.")


class Prompts(unittest.TestCase):
    def test_correction_prompt_has_the_context(self):
        p = mon.correction_prompt("engine twelve on seen", "FD Dispatch", ["Engine 12", "Medic 4"],
                                  ["Pleasantburg"], ["10-8"], ["seen"])
        for word in ("Engine 12", "Medic 4", "Pleasantburg", "10-8", "engine twelve on seen", "FD Dispatch",
                     "unsure of these words, so check them first: seen", "=>", "NONE"):
            self.assertIn(word, p)

    def test_incident_prompt(self):
        start = datetime(2026, 12, 5, 14, 2)
        inc = {"start": start, "end": start, "units": ["UID:1"], "note": "big one",
               "summary": {"headline": "Structure fire — Main St", "type": "fire"},
               "members": [{"start": start, "label": "FD Dispatch", "units": ["UID:1"], "text": "Engine 12 respond",
                            "parts": None}]}
        p = mon.incident_prompt(inc)
        for word in ("Structure fire", "FD Dispatch", "Engine 12 respond", "big one", "14:02:00"):
            self.assertIn(word, p)
        self.assertEqual(mon.incident_ai_key(inc), "2026-12-05 14:02:00|FD Dispatch")

    def test_system_prompt_forbids_inventing(self):
        self.assertIn("never invent", mon.AI_SYSTEM)


class UnsureWords(unittest.TestCase):
    WORDS = [[0.0, 0.3, " Engine", 0.98], [0.3, 0.6, " twelve", 0.31], [0.6, 0.9, " on", 0.97],
             [0.9, 1.2, " seen.", 0.22]]

    def test_spans(self):
        text = "Engine twelve on seen."
        spans = mon.unsure_spans(text, self.WORDS, 0.5)
        self.assertEqual([text[a:a + n] for a, n, _s in spans], ["twelve", "seen"])
        self.assertEqual(mon.unsure_spans(text, [w[:3] for w in self.WORDS], 0.5), [])   # before 1.2.14

    def test_word_set_skips_words_also_said_surely(self):
        words = self.WORDS + [[1.3, 1.5, " twelve", 0.9]]
        with mock.patch.object(mon, "transcript_words", return_value=words):
            self.assertEqual(mon.unsure_word_set(["x"] * 11, 0.5), {"seen"})

    def test_corrected_transcripts_have_no_word_times(self):
        row = ["2026-12-05 14:00:00", "", "", "", "", "", "", "a.mp3", "text", "small.en (corrected)", ""]
        self.assertEqual(mon.transcript_words(row), [])

    def test_confidence_is_kept_with_the_word_times(self):
        self.assertEqual(mon.clean_words([[0, 1, " a", 0.4567], [1, 2, " b"]]), [[0, 1, " a", 0.457], [1, 2, " b"]])
        worker = (Path(mon.__file__).parent / "transcribe_worker.py").read_text(encoding="utf-8")
        self.assertIn('getattr(w, "probability"', worker)

    def test_live_transcript_draws_them(self):
        self.assertIn('e.get("unsure")', SOURCE)
        self.assertIn("def mark_entry(self, entry, row)", SOURCE)


class Storage(unittest.TestCase):
    def test_store_and_load(self):
        mon.ai_store("test.json", "k", {"text": "hi"})
        self.assertEqual(mon.ai_load("test.json")["k"]["text"], "hi")
        self.assertTrue(str(mon.AI_DIR).startswith(str(mon.DATA_DIR)))

    def test_diff_marks_changed_words(self):
        before = mon.diff_html("engine twelve on seen", "Engine 12 on scene", False)
        after = mon.diff_html("engine twelve on seen", "Engine 12 on scene", True)
        self.assertIn("seen</span>", before)
        self.assertIn("scene</span>", after)
        self.assertNotIn(">on</span>", after)

    def test_report_section(self):
        data = {"day": "2026-12-04", "calls": 0}
        self.assertNotIn("The day in words", mon.daily_report_html(data))
        self.assertIn('data["ai_summary"] = day_ai_summary(day)', SOURCE)
        self.assertIn("The day in words", SOURCE)


class Assistant(unittest.TestCase):
    def setUp(self):
        self.w = monitor(fresh=True)
        self.ai = self.w.ai
        self.ai.finished = types.SimpleNamespace(emit=lambda *a: self.ai._done(*a), connect=lambda *a: None)

    def wait(self):
        end = time.monotonic() + 5
        while self.ai.pending and time.monotonic() < end:
            time.sleep(0.01)
        self.assertFalse(self.ai.pending)

    def test_off_by_default(self):
        self.assertFalse(self.ai.enabled())

    def test_a_request_runs_in_the_background_and_calls_back(self):
        got = []
        with mock.patch.object(mon, "ai_request", return_value="ready"):
            self.ai.ask("test", "", "s", "p", lambda text, error: got.append((text, error)),
                        opts=opts(backend="ollama"))
            self.wait()
        self.assertEqual(got, [("ready", None)])

    def test_errors_come_back_as_text(self):
        got = []

        def boom(*a, **k):
            raise mon.AiError("no answer")
        with mock.patch.object(mon, "ai_request", side_effect=boom):
            self.ai.ask("test", "", "s", "p", lambda text, error: got.append((text, error)),
                        opts=opts(backend="ollama"))
            self.wait()
        self.assertEqual(got, [(None, "no answer")])

    def test_incident_summary_is_kept(self):
        start = datetime(2026, 12, 5, 15, 0)
        inc = {"start": start, "end": start, "units": [], "summary": {"headline": "H", "type": "other"},
               "members": [{"start": start, "label": "PD", "units": [], "text": "x", "parts": None}]}
        got = []
        with mock.patch.object(mon, "ai_request", return_value="A short summary."):
            self.ai.summarize_incident(inc, lambda text, error: got.append(text))
            self.wait()
        self.assertEqual(got, ["A short summary."])
        self.assertEqual(mon.incident_ai_summary(inc)["text"], "A short summary.")

    def test_daily_summary_is_due_only_when_on(self):
        self.assertEqual(self.ai.daily_due(), [])
        self.w.settings.setValue("ai/backend", "ollama")
        with mock.patch.object(mon, "history_days", return_value=["2026-12-01", "2026-12-02", "2026-12-05"]):
            self.assertEqual(self.ai.daily_due("2026-12-05"), ["2026-12-01", "2026-12-02"])
            self.w.settings.setValue("ai/daily", "false")
            self.assertEqual(self.ai.daily_due("2026-12-05"), [])
        self.w.settings.setValue("ai/backend", "off")
        self.w.settings.setValue("ai/daily", "true")

    def test_suggest_correction_sends_names_and_vocabulary(self):
        prompts = []
        self.w.settings.setValue("ai/backend", "ollama")
        self.addCleanup(self.w.settings.setValue, "ai/backend", "off")
        self.w.settings.setValue("transcribe/vocabulary", "Pleasantburg, Wade Hampton")
        with mock.patch.object(mon, "ai_request", side_effect=lambda o, s, p, *a, **k: prompts.append(p) or "x"):
            self.ai.suggest_correction("engine twelve", "FD Dispatch", lambda *a: None)
            self.wait()
        self.assertIn("Pleasantburg", prompts[0])
        self.assertIn("engine twelve", prompts[0])

    def test_windows_have_the_buttons(self):
        for text in ('"SUGGEST CORRECTION"', '"AI SUMMARY"', '("AI SUMMARY", self.ai_summary)',
                     "def mark_unsure(self, tr)", "def show_ai_summary(self, inc)", "def resave_day(self, day)"):
            self.assertIn(text, SOURCE)

    def test_settings_page_builds(self):
        with mock.patch.object(self.w.sdrtrunk, "start"), mock.patch.object(self.w.gqrx, "start"), \
                mock.patch.object(self.w.gps, "start"):
            self.w.open_settings("ai")
            win = self.w.settings_window
            keys = {f.key for f in win.pages["ai"]["fields"]}
        self.assertTrue({"ai/backend", "ai/ollama_model", "ai/claude_key", "ai/unsure", "ai/daily"} <= keys)


if __name__ == "__main__":
    unittest.main()
