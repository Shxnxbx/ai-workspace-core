import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("budget", ROOT / "scripts/context_budget.py")
budget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget)

class BudgetTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def file(self, name, data):
        file = self.root / name
        file.write_bytes(data)
        return file

    def test_exact_bytes_and_dedup(self):
        path = self.file("a", "ñ".encode())
        self.assertEqual(budget.measure([path, path]), {"files": 1, "bytes": 2})

    def test_saving(self):
        a = self.file("a", b"0123456789")
        b = self.file("b", b"1234")
        result = budget.compare([a], [b])
        self.assertEqual(result["bytes_saved"], 6)
        self.assertEqual(result["percent_bytes_saved"], 60.0)

    def test_increase(self):
        a = self.file("a", b"a")
        b = self.file("b", b"abc")
        self.assertEqual(budget.compare([a], [b])["bytes_saved"], -2)

    def test_empty_baseline(self):
        a = self.file("a", b"")
        self.assertIsNone(budget.compare([a], [a])["percent_bytes_saved"])

    def test_missing_and_invalid(self):
        with self.assertRaises(FileNotFoundError):
            budget.measure([self.root / "missing"])
        with self.assertRaises(UnicodeDecodeError):
            budget.measure([self.file("binary", b"\xff")])
        with self.assertRaises(ValueError):
            budget.measure([self.root])

if __name__ == "__main__":
    unittest.main()
