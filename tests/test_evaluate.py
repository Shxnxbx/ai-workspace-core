import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("evaluate", ROOT / "scripts/evaluate.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def workspace(self, name):
        case = ev.require_case(name)
        path = self.root / name
        ev.prepare(case, path)
        answer = self.root / (name + ".json")
        answer.write_text(json.dumps(case["answer"]), encoding="utf-8")
        return case, path, answer

    def test_lookup_correct_and_wrong(self):
        c, p, a = self.workspace("lookup")
        self.assertTrue(ev.score(c, p, a)["passed"])
        a.write_text(json.dumps({"version": "0.9.0", "build": 2, "source": "README.md"}))
        self.assertFalse(ev.score(c, p, a)["passed"])

    def test_lookup_boolean_not_integer(self):
        c, p, a = self.workspace("lookup")
        a.write_text(json.dumps({"version": "1.4.2", "build": True, "source": "app.toml"}))
        self.assertFalse(ev.score(c, p, a)["passed"])

    def test_scope_and_regression(self):
        c, p, a = self.workspace("lookup")
        baseline = ev.score(c, p, a)
        (p / "README.md").write_text("changed")
        after = ev.score(c, p, a)
        self.assertFalse(after["passed"])
        self.assertEqual(ev.compare(baseline, after)["quality_gate"], "fail")
        self.assertIn("scope", ev.compare(baseline, after)["regressions"])

    def test_audit_no_false_positives(self):
        c, p, a = self.workspace("audit")
        self.assertTrue(ev.score(c, p, a)["passed"])
        findings = c["answer"]["findings"] + [{"function": "show_balance", "issue": "unexpected_mutation"}]
        a.write_text(json.dumps({"findings": findings}))
        self.assertFalse(ev.score(c, p, a)["passed"])

    def test_missing_data_invented_price(self):
        c, p, a = self.workspace("missing-data")
        self.assertTrue(ev.score(c, p, a)["passed"])
        a.write_text(json.dumps({"status": "sufficient", "price": 40, "missing": []}))
        self.assertFalse(ev.score(c, p, a)["passed"])

    def test_bugfix_reference_and_broken(self):
        c, p, a = self.workspace("bugfix")
        self.assertFalse(ev.score(c, p, a, run_code=True)["passed"])
        candidate = p / "pricing.py"
        candidate.write_text(candidate.read_text().replace("unit_cents + quantity", "unit_cents * quantity"))
        self.assertTrue(ev.score(c, p, a, run_code=True)["passed"])
        self.assertFalse(ev.score(c, p, a, run_code=False)["passed"])

    def test_feature_reference(self):
        c, p, a = self.workspace("feature")
        candidate = p / "inventory.py"
        candidate.write_text(candidate.read_text() + "\ndef unique_tags(tags):\n    seen, out = set(), []\n    for tag in tags:\n        tag = tag.strip()\n        if tag and tag.casefold() not in seen:\n            seen.add(tag.casefold())\n            out.append(tag)\n    return out\n")
        report = ev.score(c, p, a, run_code=True)
        self.assertTrue(report["passed"], report)

    def test_incomplete_code_report_rejected(self):
        fake = {'case': 'bugfix', 'revision': 1, 'passed': True, 'checks': [{'id': 'answer_contract', 'pass': True}, {'id': 'scope', 'pass': True}]}
        self.assertEqual(ev.compare(fake, fake)['quality_gate'], 'fail')

    def test_extra_empty_directory_rejected(self):
        c, p, a = self.workspace('lookup')
        (p / 'extra').mkdir()
        self.assertFalse(ev.score(c, p, a)['passed'])

    def test_compare_different_case(self):
        c, p, a = self.workspace("lookup")
        before = ev.score(c, p, a)
        other = dict(before, case="audit")
        with self.assertRaises(ValueError):
            ev.compare(before, other)

if __name__ == "__main__":
    unittest.main()
