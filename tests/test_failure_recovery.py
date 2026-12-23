import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("recovery", ROOT / "scripts/failure_recovery.py")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)

class RecoveryTests(unittest.TestCase):
    def plan(self, failure, **kwargs):
        return recovery.plan(dict(operation="read", failure=failure, attempts=1,
                                  same_strategy_attempts=1, remaining_attempts=2) | kwargs)

    def test_transient_single_retry(self):
        self.assertEqual(self.plan("transient")["action"], "retry_read_once")
        self.assertFalse(self.plan("transient")["execute"])
        self.assertEqual(self.plan("transient", attempts=2, same_strategy_attempts=2)["action"], "report_blocker")

    def test_equivalent_alternative(self):
        alt = dict(alternative_available=True, alternative_authorized=True, alternative_equivalent=True)
        self.assertEqual(self.plan("transient", attempts=2, same_strategy_attempts=2, **alt)["action"], "change_strategy")
        alt["alternative_equivalent"] = False
        self.assertEqual(self.plan("transient", attempts=2, same_strategy_attempts=2, **alt)["action"], "report_blocker")

    def test_deny_never_bypass(self):
        for failure in ("permission_denied", "security_denied", "quota"):
            self.assertEqual(self.plan(failure, alternative_available=True, alternative_authorized=True,
                                       alternative_equivalent=True)["action"], "stop")

    def test_unknown_write(self):
        self.assertEqual(self.plan("timeout", operation="write", verification_available=True)["action"], "verify_outcome")
        self.assertEqual(self.plan("timeout", operation="write")["action"], "report_blocker")

    def test_known_rejection_not_automatic(self):
        self.assertEqual(self.plan("invalid_request", operation="write", write_rejected_confirmed=True)["action"],
                         "review_before_retry")

    def test_rate_limit(self):
        self.assertEqual(self.plan("rate_limit")["action"], "report_blocker")
        self.assertEqual(self.plan("rate_limit", retry_after_seconds=90)["retry_after_seconds"], 90)
        self.assertEqual(self.plan("rate_limit", operation="write", verification_available=True,
                                   retry_after_seconds=90)["action"], "defer")

    def test_budget(self):
        self.assertEqual(self.plan("transient", remaining_attempts=0)["action"], "report_blocker")
        self.assertEqual(self.plan("timeout", attempts=3)["action"], "report_blocker")

    def test_invalid_request_and_correction(self):
        self.assertEqual(self.plan("invalid_request")["action"], "report_blocker")
        self.assertEqual(self.plan("invalid_request", correction_verified=True)["action"], "correct_read_once")

    def test_unknown_evidence_not_assumed(self):
        self.assertEqual(self.plan("unknown", verification_available=True)["action"], "verify_evidence")
        self.assertEqual(self.plan("authentication")["action"], "request_authorized_access")

    def test_invalid_history(self):
        with self.assertRaises(ValueError):
            self.plan("transient", attempts=1, same_strategy_attempts=2)

if __name__ == "__main__":
    unittest.main()
