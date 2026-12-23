import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import autonomy as a, continuation as c, token_usage as t, source_packet as sp


def trace(key, cached=0, text="ok"):
    events = [dict(type="thread.started", thread_id=key), dict(type="turn.started"),
              dict(type="item.completed", item=dict(id="a", type="agent_message",
                                                    phase="final_answer", text=text)),
              dict(type="turn.completed", usage=dict(input_tokens=8, cached_input_tokens=cached,
                                                       output_tokens=2))]
    return "\r\n".join(json.dumps(e, ensure_ascii=False) for e in events).encode()


class AutonomyTests(unittest.TestCase):
    def setUp(self):
        self.base = c.Baseline("project", "rev", "initial", "requirements", "same")
        self.seen = set()

    def stages(self, tag):
        return [dict(name=name, checks={str(j): True for j in range(i + 1)}, seconds=1,
                     artifact=sp.fingerprint("initial"), trace=trace(tag + name))
                for i, name in enumerate(a.STAGES)]

    def score(self, stages, extra=None, interventions=0):
        return a.score(stages, baseline=self.base, rework=extra or [],
                       interventions=interventions, seen=self.seen)

    def test_baseline_and_handoff(self):
        self.assertEqual(self.base.verify("initial"), "initial")
        with self.assertRaises(ValueError):
            self.base.verify("changed")
        cp = c.checkpoint("p", "req", "source", 1, "secret-note")
        self.assertIn("secret-note", c.resume("p", "req", "source", 2, cp))
        self.assertNotIn("secret-note", c.resume("p", "req", "source", 2, cp, independent=True))
        for args in [("p", "req", "other", 2), ("q", "req", "source", 2),
                     ("p", "changed", "source", 2), ("p", "req", "source", 3)]:
            with self.assertRaises(ValueError):
                c.resume(*args, cp)

    def test_quality_before_savings(self):
        direct = self.score(self.stages("a"))
        stages = self.stages("b")
        stages[-1]["checks"]["0"] = False
        guided = self.score(stages)
        self.assertFalse(guided["autonomous"])
        self.assertEqual(guided["lost"]["delivery"], ["0"])
        self.assertIsNone(a.compare(direct, guided)["tokens_saved"])
        self.assertTrue(direct["first_pass"])

    def test_rework_and_interventions(self):
        report = self.score(self.stages("a"), [dict(trace=trace("retry"), seconds=3)], 1)
        self.assertFalse(report["first_pass"])
        self.assertFalse(report["autonomous"])
        self.assertEqual(report["usage"]["total_input_plus_output"], 60)
        self.assertEqual(report["seconds"], 8)

    def test_variant_drift_and_reuse(self):
        direct = self.score(self.stages("a"))
        guided = self.score(self.stages("b"))
        self.assertEqual(a.compare(direct, guided)["tokens_saved"], 0)
        with self.assertRaises(ValueError):
            a.compare(direct, direct)
        with self.assertRaises(ValueError):
            a.compare(direct, guided | {"baseline": "other"})
        with self.assertRaises(ValueError):
            self.score(self.stages("a"))

    def test_missing_stage_or_source(self):
        stages = self.stages("a")
        with self.assertRaises(ValueError):
            self.score(stages[:-1])
        stages[0]["artifact"] = "changed"
        with self.assertRaises(ValueError):
            self.score(stages)
        self.assertFalse(self.seen)

    def test_jsonl_unicode(self):
        text = "a\u2028b\u2029c\u0085d"
        raw = trace("a", text=text)
        for data in [raw, raw.decode().encode("utf-16")]:
            self.assertTrue(t.parse_data(data, text)["exact_answer_checked"])
            self.assertEqual(a.packet_trial.trace_result(data)[0], text)

    def test_series(self):
        self.assertEqual(t.summarize(iter([trace("a", 8)])), 0)
        totals = t.parse_series(x for x in [trace("a", None), trace("b", 1)])
        self.assertEqual(totals["total_input_plus_output"], 20)
        self.assertIsNone(totals["uncached_input_tokens"])
        self.assertIsNone(totals["cached_input_tokens"])
        for bad in ([], [trace("a"), trace("bad", 10)]):
            with self.assertRaises(ValueError):
                t.parse_series(bad)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / n for n in ("a", "b")]
            for p in paths:
                p.write_bytes(trace(p.name))
            cmd = [sys.executable, "-B", t.__file__, "--series"]
            self.assertEqual(json.loads(subprocess.check_output(cmd + paths))["turns"], 2)
            for args in ([paths[0]] * 2, [paths[0], "--expect", "ok"]):
                self.assertNotEqual(subprocess.run(cmd + args, capture_output=True).returncode, 0)
