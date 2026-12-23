import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("review_improvement", ROOT / "scripts/review_improvement.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
BASE, CANDIDATE = "a" * 40, "b" * 40

class ImprovementTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "base": BASE, "candidate": CANDIDATE, "problem": "synthetic",
            "evidence": "fixture", "change": "candidate", "rollback": "revert",
            "author": "implementer",
            "review": {"reviewer": "verifier", "candidate": CANDIDATE,
                       "verdict": "pass", "evidence": "fixture"},
            "checks": {key: {"status": "pass", "evidence": "fixture"}
                       for key in mod.REQUIRED_CHECKS},
        }
    def assess(self):
        return mod.assess(self.record, BASE, CANDIDATE)
    def test_ready_is_not_approval(self):
        self.record["approved"] = True
        result = self.assess()
        self.assertEqual(result["readiness"], "ready_for_human_review")
        self.assertFalse(result["authorized"])
        self.assertFalse(result["execute"])
    def test_missing_check(self):
        del self.record["checks"]["quality"]
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_regression(self):
        self.record["checks"]["regressions"]["status"] = "fail"
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_stale_review(self):
        self.record["review"]["candidate"] = BASE
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_stale_base(self):
        self.record["base"] = "c" * 40
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_same_reviewer(self):
        self.record["review"]["reviewer"] = " IMPLEMENTER "
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_dispute(self):
        self.record["disputed"] = True
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_extra_failure(self):
        self.record["checks"]["security"] = {"status": "fail", "evidence": "fixture"}
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_empty_evidence(self):
        self.record["review"]["evidence"] = " "
        self.assertEqual(self.assess()["readiness"], "blocked")
    def test_invalid_revision(self):
        with self.assertRaises(ValueError):
            mod.assess(self.record, BASE, BASE)
