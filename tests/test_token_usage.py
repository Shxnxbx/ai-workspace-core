import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tokens", ROOT / "scripts/token_usage.py")
tokens = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tokens)

class TokenUsageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def trace(self, name, usage, answer="0.6.0+6", extra=(), encoding="utf-8"):
        events = [{"type": "item.completed", "item": {"type": "agent_message", "text": answer}},
                  {"type": "turn.completed", "usage": usage}, *extra]
        path = self.root / name
        path.write_text("\n".join(map(json.dumps, events)), encoding=encoding)
        return path

    def test_comparison(self):
        a = self.trace("before", {"input_tokens": 100, "cached_input_tokens": 40, "output_tokens": 20})
        b = self.trace("after", {"input_tokens": 50, "cached_input_tokens": 20, "output_tokens": 10})
        result = tokens.compare(a, b, "0.6.0+6")
        self.assertEqual(result["before"]["uncached_input_tokens"], 60)
        self.assertEqual(result["total_tokens_saved"], 60)
        self.assertEqual(result["percent_total_tokens_saved"], 50)

    def test_missing_cache_is_unknown(self):
        a = self.trace("a", {"input_tokens": 12, "output_tokens": 3})
        self.assertIsNone(tokens.parse_trace(a)["uncached_input_tokens"])

    def test_utf16(self):
        a = self.trace("win", {"input_tokens": 12, "output_tokens": 3}, encoding="utf-16")
        self.assertEqual(tokens.parse_trace(a)["total_input_plus_output"], 15)

    def test_wrong_answer(self):
        a = self.trace("a", {"input_tokens": 12, "output_tokens": 3}, answer="wrong")
        with self.assertRaises(ValueError):
            tokens.parse_trace(a, "0.6.0+6")

    def test_failed_or_duplicate(self):
        for extra in ({"type": "turn.failed"}, {"type": "turn.completed", "usage": {}}):
            a = self.trace("a", {"input_tokens": 12, "output_tokens": 3}, extra=[extra])
            with self.assertRaises(ValueError):
                tokens.parse_trace(a)

    def test_invalid_usage(self):
        for usage in ({"input_tokens": 1}, {"input_tokens": 1, "output_tokens": -2},
                      {"input_tokens": 1, "output_tokens": 2, "cached_input_tokens": 3}):
            with self.assertRaises(ValueError):
                tokens.parse_trace(self.trace("a", usage))

if __name__ == "__main__":
    unittest.main()
