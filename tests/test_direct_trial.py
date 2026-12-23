import json
from pathlib import Path
import tempfile
import unittest

from scripts import direct_trial as trial


class TrialTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cases = [("one\nsource", [True]), ("two\nsource", [2])]
        self.settings = dict(model="model", effort="medium", sandbox="read-only", cli="1")
        self.seen = set()

    def write(self, name, answer, tid=None, ok=True, tokens=10):
        n, i, mode, attempt = name.split("-")
        question = self.jobs[int(i)][0]
        fp, opts = trial.prepare(question, mode)
        meta = dict(self.settings, seconds=2, ok=ok, opts=opts, fp=fp)
        path = self.root / ("demo-" + name)
        path.with_suffix(".meta").write_text(json.dumps(meta))
        events = [dict(type="thread.started", thread_id=tid or name), dict(type="turn.started"),
                  dict(type="item.completed", item=dict(id="a", type="agent_message",
                                                       phase="final_answer", text=json.dumps(answer))),
                  dict(type="turn.completed", usage=dict(input_tokens=tokens, cached_input_tokens=5,
                                                         output_tokens=2))]
        path.with_suffix(".jsonl").write_text("\n".join(map(json.dumps, events)))

    def fixtures(self):
        prompt = trial.bundle([q for q, _ in self.cases], shared_read_only=True)
        self.jobs = self.cases + [(prompt, [[True], [2]])]
        for mode in trial.MODES:
            for n in (1, 2):
                for i, (_, answer) in enumerate(self.jobs):
                    self.write(f"{n}-{i}-{mode}-1", answer)

    def replay(self):
        return trial.replay(self.root, "demo", self.cases, self.settings, rounds=2,
                            shared_read_only=True, seen=self.seen)

    def test_equal_work(self):
        self.fixtures()
        result = trial.compare([self.replay()])
        self.assertEqual(len(self.seen), 12)
        self.assertEqual(result["single"]["direct"]["total"], 48)
        self.assertEqual(result["group"]["selective"]["total"], 24)
        self.assertEqual(result["group"]["selective"]["passed"], 4)
        self.assertEqual(result["group"]["saved_tokens"], 0)
        self.assertEqual(result["group"]["per_task"]["direct"]["total"], 6)
        with self.assertRaises(ValueError):
            self.replay()

    def test_mismatch_blocks_savings(self):
        self.fixtures()
        self.write("1-0-selective-1", [1])
        result = trial.compare([self.replay()])
        self.assertIsNone(result["single"]["saved_tokens"])
        self.assertIsNone(result["single"]["per_task"])

    def test_extra_missing_or_reused(self):
        self.fixtures()
        self.write("1-0-direct-2", [True])
        with self.assertRaises(ValueError):
            self.replay()
        self.assertFalse(self.seen)
        (self.root / "demo-1-0-direct-2.meta").unlink()
        (self.root / "demo-1-0-direct-2.jsonl").unlink()
        self.write("1-0-direct-1", [True], tid="2-0-direct-1")
        with self.assertRaises(ValueError):
            self.replay()
        (self.root / "demo-1-0-direct-1.meta").unlink()
        with self.assertRaises(ValueError):
            self.replay()

    def test_measured_retry_and_regression(self):
        self.fixtures()
        self.write("1-0-selective-1", [], ok=False)
        self.write("1-0-selective-2", [True])
        result = trial.compare([self.replay()])["single"]
        self.assertEqual(result["saved_tokens"], -12)
        self.assertEqual(result["selective"]["seconds"], 10)
        self.assertEqual(result["selective"]["retries"], 1)
        self.assertIn("seconds", result["regressions"])

    def test_equal_counts_by_project(self):
        self.fixtures()
        report = self.replay()
        report["single_direct"]["tasks"] += 1
        with self.assertRaises(ValueError):
            trial.compare([report])

    def test_invalid_trace_and_settings(self):
        self.fixtures()
        self.settings["model"] = "changed"
        with self.assertRaises(ValueError):
            self.replay()
        self.settings["model"] = "model"
        (self.root / "demo-1-0-direct-1.jsonl").write_text("")
        with self.assertRaises(ValueError):
            self.replay()

    def test_scope_and_budget(self):
        with self.assertRaises(ValueError):
            trial.bundle(["one\ns", "two\ns"])
        for questions in (["one\ns", "two\nt"], ["one\ns"] * 2,
                          ["one\ns", "two"], ["one\ns", "x" * 8192 + "\ns"]):
            with self.assertRaises(ValueError):
                trial.bundle(questions, shared_read_only=True)
