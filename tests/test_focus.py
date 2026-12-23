import json
from pathlib import Path
import tempfile
import unittest

from scripts import focus as f, focus_trial as t, source_packet as sp


class FocusTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "example.txt"
        self.file.write_bytes("uno\ndos\ntres".encode())
        self.scope = f.Scope("rev", "example.txt", 2, 2)
        self.key, _ = f.snapshot(self.root, self.scope)

    def transfer(self):
        return f.handoff(self.root, self.scope, self.key, {"length": 3},
                         validate=lambda a, s: a == {"length": len(s)})

    def test_scoped_reuse(self):
        excerpt = f.brief(self.root, self.scope, "task")
        self.assertIn("dos", excerpt)
        self.assertNotIn("uno", excerpt)
        brief = f.brief(self.root, self.scope, "task", evidence=self.transfer())
        self.assertIn('"length":3', brief)
        self.assertNotIn("dos", brief)

    def test_drift_outside_excerpt(self):
        evidence = self.transfer()
        self.file.write_bytes(b"other\ndos\ntres")
        with self.assertRaises(ValueError):
            f.brief(self.root, self.scope, "task", evidence=evidence)
        with self.assertRaises(ValueError):
            self.transfer()

    def test_scope_and_validation(self):
        evidence = self.transfer()
        for rev, first, last in [("new", 2, 2), ("rev", 0, 1), ("rev", 1, 4),
                                 ("rev", 2, 1), ("rev", True, 2), ("rev", 1, 2)]:
            with self.assertRaises(ValueError):
                f.brief(self.root, f.Scope(rev, "example.txt", first, last), "t", evidence=evidence)
        with self.assertRaises(ValueError):
            f.handoff(self.root, self.scope, self.key, {"wrong": 1}, validate=lambda a, s: False)

    def test_tools(self):
        request = dict(operation="read", source="provided")
        self.assertEqual(f.options(request, []), [])
        self.assertEqual(f.options(request, [], self_contained=True), ["--disable", "apps"])
        for change in (dict(high_stakes=True), dict(operation="write"), dict(source="account")):
            self.assertEqual(f.options(request | change, [], self_contained=True), [])

    def test_percent(self):
        self.assertIsNone(t.percent(0, 2))
        self.assertEqual(t.percent(3, 4), -33.33)
        self.assertEqual(t.percent(10, 7), 30)

    def test_code_and_audit(self):
        self.assertFalse(t.match("code", dict(expr="print(1)")))
        self.assertFalse(t.match("audit", t.expected["audit"] | {"bool_as_int": 0}))

    def test_replay(self):
        root = Path(__file__).resolve().parents[1]
        for variant in ("base", "focus"):
            worker = None
            for key in t.tasks:
                prompt, digest, opts = t.prepare(root, key, variant, worker)
                answer = t.expected.get(key, dict(expr="round(100*(before-after)/before,2) if before else None"))
                if key == "worker":
                    worker = dict(digest=digest, answer=answer)
                path = self.root / (key + "-" + variant)
                meta = dict(digest=digest, prompt=sp.fingerprint(prompt), opts=opts, seconds=2)
                path.with_suffix(".meta").write_text(json.dumps(meta))
                events = [dict(type="thread.started", thread_id=path.name), dict(type="turn.started"),
                          dict(type="item.completed", item=dict(id="a", type="agent_message",
                                                               phase="final_answer", text=json.dumps(answer))),
                          dict(type="turn.completed", usage=dict(input_tokens=10, cached_input_tokens=5,
                                                                  output_tokens=2))]
                path.with_suffix(".jsonl").write_text("\n".join(map(json.dumps, events)))
        totals = t.compare(root, self.root)
        self.assertEqual(totals["focus"]["delegation"]["seconds"], 4)
        self.assertEqual(totals["base"]["combined"]["total"], 60)
        self.assertEqual(totals["focus"]["combined"]["uncached"], 25)
        path.with_suffix(".meta").write_text(json.dumps(meta | {"prompt": "drift"}))
        with self.assertRaises(ValueError):
            t.compare(root, self.root)
