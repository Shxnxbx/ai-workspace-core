import json
from pathlib import Path
import tempfile
import unittest

from scripts import evaluate, packet_trial, quality_usage, source_packet
from scripts.chat_tasks import run


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = evaluate.require_case("lookup")
        self.target = self.root / "fixture"
        self.cfg = packet_trial.prepare(self.case, self.target, "after")
        self.settings = dict(model="example", effort="medium", sandbox="read-only",
                             cli="test", instructions="test")
        self.answer = json.dumps(self.case["answer"])

    def test_lossless_and_order(self):
        files = self.case["files"]
        body = source_packet.packet(self.target, [*reversed(files), *files])
        self.assertEqual(json.loads(body.split("\n", 1)[1]), files)
        self.assertEqual(self.cfg["fingerprint"], source_packet.fingerprint(body))

    def test_unsafe_and_oversized(self):
        for name in ("../outside", ".hidden", self.target / "app.toml", "bad:stream"):
            with self.assertRaises(ValueError):
                source_packet.packet(self.target, [name])
        for raw in (b"x" * 8193, b"\x00", b"\xff", b"\t" * 5000):
            (self.target / "big").write_bytes(raw)
            with self.assertRaises(ValueError):
                source_packet.packet(self.target, ["big"])

    def test_changes_invalidate(self):
        (self.target / "app.toml").write_text("new")
        with self.assertRaises(ValueError):
            source_packet.check(source_packet.packet(self.target, self.case["files"]), self.cfg["fingerprint"])
        with self.assertRaises(ValueError):
            self.report()

    def test_code_uses_standard_flow(self):
        with self.assertRaises(ValueError):
            packet_trial.prepare(evaluate.require_case("bugfix"), self.root / "code", "after")

    def report(self, variant="before", extra=(), answer=None):
        trace = self.root / "test.jsonl"
        events = [dict(type="thread.started", thread_id=variant), dict(type="turn.started"),
                  *extra, dict(type="item.completed", item=dict(id="last", type="agent_message", phase="final_answer",
                                                                text=answer or self.answer)),
                  dict(type="turn.completed", usage=dict(input_tokens=100, cached_input_tokens=90, output_tokens=5))]
        trace.write_text("\n".join(map(json.dumps, events)), encoding="utf8")
        return packet_trial.score_trace(self.case, self.target, variant, trace, self.cfg["fingerprint"],
                                        1.5, self.settings)

    def test_rejects_delegation_failure_and_duplicates(self):
        for event in (dict(type="item.completed", item=dict(type="collab_tool_call")), dict(type="turn.failed")):
            with self.assertRaises(ValueError):
                self.report(extra=[event])
        with self.assertRaises(ValueError):
            self.report(answer='{"a":1,"a":2}')

    def test_gates_both_sides(self):
        before, after = self.report(), self.report("after")
        for change in (dict(passed=False), dict(checks=before["checks"][:1]), dict(fingerprint="b"*64),
                       dict(usage={}), dict(settings=self.settings | dict(effort="low")),
                       dict(seconds=float("nan")), dict(revision=True)):
            for pair in ((before | change, after), (before, after | change)):
                with self.assertRaises((ValueError, KeyError)):
                    quality_usage.compare(*pair)
        with self.assertRaises(ValueError):
            quality_usage.compare(before, self.report("after", answer="{}"))

    def test_usage_can_increase(self):
        before = self.report()
        after = self.report("after")
        after["usage"]["output_tokens"] += 1
        after["usage"]["total_input_plus_output"] += 1
        result = quality_usage.compare(before, after)
        self.assertEqual(result["saved"]["total"], -1)
        self.assertEqual(result["before"]["uncached"], 10)
        self.assertEqual(result["before"]["total"], 105)

    def test_bad_trace_and_reused_thread(self):
        for event in (dict(type="item.started", item=dict(type="collab_tool_call", id="x")),
                      dict(type="item.completed", item=dict(type="command_execution", id="x", status="failed", exit_code=1)),
                      dict(type="turn.started"), dict(type="item.started", item=dict(type="command_execution", id="x"))):
            with self.assertRaises(ValueError):
                self.report(extra=[event])
        before, after = self.report(), self.report("after")
        for change in (dict(fingerprint="0" * 64), dict(trace_id=before["trace_id"])):
            with self.assertRaises(ValueError):
                quality_usage.compare(before | change, after | change)

    def test_dependency_changes_without_task_version_change(self):
        db = self.root / "board"
        run(db, "init", actor="lead")
        common = dict(actor="lead", chat="control", next="step")
        for task, deps in (("a", []), ("b", ["a"])):
            run(db, "new", task, **common, goal="g", base="r", criteria="c", scope="s", depends=deps)
        first = run(db, "handoff", "b", fingerprint=True)
        self.assertEqual(first["waiting"], ["a"])
        self.assertTrue(run(db, "handoff", "b", if_unchanged=first["fingerprint"])["unchanged"])
        run(db, "assign", "a", **common, version=1, owner="dev", to="worker")
        worker = dict(actor="dev", chat="worker", next="step")
        run(db, "accept", "a", **worker, version=2)
        run(db, "submit", "a", **worker, version=3, revision="v", evidence="test")
        run(db, "verify", "a", actor="qa", chat="review", version=4, revision="v", evidence="test")
        updated = run(db, "handoff", "b", if_unchanged=first["fingerprint"])
        self.assertEqual(updated["version"], first["version"])
        self.assertEqual(updated["waiting"], [])
        self.assertNotEqual(updated["fingerprint"], first["fingerprint"])
        self.assertNotIn("fingerprint", run(db, "handoff", "b"))
