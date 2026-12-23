import json
from pathlib import Path
import tempfile
import unittest

from scripts import batch_trial as trial, evaluate, read_batch, source_packet


class ReadBatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "trial"
        self.prompts = trial.prepare(self.root)
        self.folder = self.root / "batch"
        self.manifest, _ = trial.specification()
        self.key = source_packet.fingerprint(self.prompts["batch"])
        self.answers = {name: evaluate.require_case(name)["answer"] for name in trial.CASES}
        opts = dict(sandbox="read-only", instructions="guide", model="model", effort="medium", cli="cli")
        self.settings = {key: opts.copy() for key in trial.RUNS}

    def test_scoped_sources_and_complete_content(self):
        data = json.loads(self.prompts["batch"].split("\n", 1)[1])
        for name in trial.CASES:
            case = evaluate.require_case(name)
            self.assertEqual(data["jobs"][name]["question"], case["prompt"])
            self.assertEqual({k: data["sources"][k] for k in data["jobs"][name]["files"]}, case["files"])
        self.assertEqual(read_batch.unpack(self.folder, self.manifest, self.key,
                                           json.dumps(self.answers)), self.answers)

    def test_shared_source_once(self):
        job = self.manifest["jobs"][0]
        self.manifest["jobs"].append(job | dict(id="other"))
        body = read_batch.build(self.folder, self.manifest)
        self.assertEqual(len(json.loads(body.split("\n", 1)[1])["sources"]), 4)

    def test_exclusions(self):
        first, *rest = self.manifest["jobs"]
        for change in (dict(shareable=1), dict(shareable=False), dict(id=rest[0]["id"]),
                       dict(question=""), dict(files=[]), dict(question="x"*8192),
                       dict(files=["../other"]), dict(mode="write")):
            with self.assertRaises(ValueError):
                read_batch.build(self.folder, self.manifest | dict(jobs=[first | change, *rest]))

    def test_response_keys_and_freshness(self):
        for response in ("{}", "[]", '{"a":1,"a":2}', json.dumps(self.answers | {"new": {}}),
                         json.dumps(self.answers | {"lookup": None})):
            with self.assertRaises(ValueError):
                read_batch.unpack(self.folder, self.manifest, self.key, response)
        (self.folder / "app.toml").write_text("different")
        with self.assertRaises(ValueError):
            read_batch.unpack(self.folder, self.manifest, self.key, json.dumps(self.answers))

    def traces(self):
        for key in trial.RUNS:
            answer = self.answers if key == "batch" else self.answers[key]
            self.write(key, answer)

    def write(self, key, answer, tid=None, cached=75):
        events = [{"type":"thread.started", "thread_id":tid or key}, {"type":"turn.started"},
                  {"type":"item.completed", "item":dict(type="agent_message", id="a", phase="final_answer",
                                                        text=json.dumps(answer))},
                  {"type":"turn.completed", "usage":dict(input_tokens=100, cached_input_tokens=cached, output_tokens=5)}]
        (self.root / (key + ".jsonl")).write_text("\n".join(map(json.dumps, events)), encoding="utf8")

    def test_uncached_can_regress(self):
        self.traces()
        self.write("batch", self.answers, cached=0)
        result = trial.compare(self.root, self.settings)
        self.assertEqual(result["saved"]["uncached"], -25)
        self.assertEqual(result["saved"]["total"], 210)
        self.assertLess(result["uncached_percent_saved"], 0)

    def test_zero_baseline(self):
        self.traces()
        for key in trial.CASES:
            self.write(key, self.answers[key], cached=100)
        self.assertIsNone(trial.compare(self.root, self.settings)["uncached_percent_saved"])

    def test_block_incomplete_or_wrong_cases(self):
        self.traces()
        for changed in ({"lookup":{}}, {"audit":{"findings":[]}}, {"missing-data":{"price":40}}):
            self.write("batch", self.answers | changed)
            with self.assertRaises(ValueError):
                trial.compare(self.root, self.settings)
        self.traces()
        self.write("audit", {})
        with self.assertRaises(ValueError):
            trial.compare(self.root, self.settings)

    def test_block_reused_trace_drift_and_mismatch(self):
        self.traces()
        self.write("batch", self.answers, tid="lookup")
        with self.assertRaises(ValueError):
            trial.compare(self.root, self.settings)
        self.traces()
        (self.folder / "app.toml").write_text("modified")
        with self.assertRaises(ValueError):
            trial.compare(self.root, self.settings)

    def test_settings_mismatch(self):
        self.traces()
        self.settings["lookup"]["model"] = "other"
        with self.assertRaises(ValueError):
            trial.compare(self.root, self.settings)

    def test_tool_call_without_shell_is_rejected(self):
        self.traces()
        trace = self.root / "batch.jsonl"
        lines = trace.read_text().splitlines()
        lines[2:2] = [json.dumps({"type": event, "item": {"id": "tool", "type": "tool_call", "tool": "exec"}})
                      for event in ("item.started", "item.completed")]
        trace.write_text("\n".join(lines))
        with self.assertRaises(ValueError):
            trial.compare(self.root, self.settings)
