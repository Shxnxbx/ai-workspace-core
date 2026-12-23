import json
import unittest

from scripts import adaptive as a, continuation, project_trial as trial, source_packet as sp


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.facts = dict(authorized=True, complete=True, linked=False, independent=False,
                          high_impact=False, reviewer_available=True)
        self.base = continuation.Baseline("project", "r1", "empty", "build", "model")
        self.seen = set()

    def route(self, **kw):
        return a.decide(**(self.facts | kw))

    def test_priority(self):
        for action, flags in [
            ("direct", {}), ("focused", dict(linked=True)), ("review", dict(independent=True)),
            ("stop", dict(authorized=False, failed=True)), ("recheck", dict(changed=True, failed=True)),
            ("gather", dict(complete=False)), ("blocked", dict(high_impact=True, reviewer_available=False)),
            ("repair", dict(failed=True)), ("diagnose", dict(failed=True, repairs=1))]:
            self.assertEqual(self.route(**flags).route, action)
        self.assertTrue(self.route(high_impact=True, failed=True).needs_review)
        self.assertEqual(trial.prompt("build", self.route()), "build")
        for flags in (dict(authorized=1), dict(repairs=True), dict(repairs=-1)):
            with self.assertRaises(ValueError):
                self.route(**flags)

    def record(self, tid, prompt, result):
        events = [dict(type="thread.started", thread_id=tid), dict(type="turn.started"),
                  dict(type="item.completed", item=dict(id="a", type="agent_message",
                                                       phase="final_answer", text=json.dumps(result))),
                  dict(type="turn.completed", usage=dict(input_tokens=10, cached_input_tokens=2,
                                                         output_tokens=3))]
        return dict(prompt=sp.fingerprint(prompt), settings="model", seconds=2,
                    trace="\n".join(map(json.dumps, events)).encode())

    def build(self, tid, passed=True, route=None):
        files = {"app": "result", "test": "test"}
        prompt = trial.prompt("build", route or self.route())
        return dict(files=files, build=self.record(tid, prompt, files), checks=dict(cli=passed))

    def score(self, attempts, mode="adaptive", **kw):
        return trial.score(self.base, mode, self.facts | kw, attempts, seen=self.seen, interventions=0)

    def test_optional_review(self):
        run = self.build("one", route=self.route(independent=True))
        with self.assertRaises(ValueError):
            self.score([run], independent=True)
        text = a.review_prompt("build", json.dumps(run["files"]))
        run.update(review=self.record("review", text, dict(findings=[])), findings_checked=True)
        result = self.score([run], independent=True)
        self.assertEqual(result["usage"]["total"], 26)
        self.assertTrue(result["autonomous"])
        self.assertEqual(len(result["sessions"]), 2)

    def test_repair(self):
        direct = self.score([self.build("one")], mode="direct")
        before = self.build("two", False)
        text = trial.prompt("build", self.route(failed=True)) + "\nfailed"
        after = dict(files={"app": "fix", "test": "test"}, checks=dict(cli=True), feedback="failed",
                     build=self.record("three", text, {"app": "fix"}))
        candidate = self.score([before, after])
        self.assertEqual(candidate["rework"], 1)
        self.assertEqual(trial.compare(direct, candidate)["delta"]["total"], 13)
        with self.assertRaises(ValueError):
            self.score([before, after])

    def test_incomplete(self):
        direct = self.score([self.build("one", False)], mode="direct")
        candidate = self.score([self.build("two")])
        self.assertIsNone(trial.compare(direct, candidate)["delta"])
        self.assertFalse(direct["complete"])

    def test_incompatible_decision_facts(self):
        direct = self.score([self.build("one")], mode="direct")
        focused = self.build("two", route=self.route(linked=True))
        candidate = self.score([focused], linked=True)
        with self.assertRaises(ValueError):
            trial.compare(direct, candidate)

    def test_no_bypass_or_unresolved_findings(self):
        for mode in ("direct", "adaptive"):
            with self.assertRaises(ValueError):
                self.score([self.build("high")], mode=mode, high_impact=True)
        run = self.build("one", route=self.route(independent=True))
        query = a.review_prompt("build", json.dumps(run["files"]))
        finding = dict(input=[], expected=[], reason="wrong output")
        run.update(review=self.record("review", query, dict(findings=[finding])),
                   findings_checked=True, unresolved=True)
        with self.assertRaises(ValueError):
            self.score([run], independent=True)
        self.assertFalse(self.seen)

    def test_drift(self):
        for field in ("settings", "prompt"):
            run = self.build("one")
            run["build"][field] = "changed"
            with self.assertRaises(ValueError):
                self.score([run])
        run = self.build("one")
        run["files"]["app"] = "modified"
        with self.assertRaises(ValueError):
            self.score([run])
        with self.assertRaises(ValueError):
            self.score([self.build("one")], authorized=False)
        with self.assertRaises(ValueError):
            self.score([self.build("one"), self.build("two")])
        self.assertFalse(self.seen)
