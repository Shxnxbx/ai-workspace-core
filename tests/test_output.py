import json
from pathlib import Path
import tempfile
import unittest

from scripts import output_trial as trial, row_output, source_packet


class OutputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "stock.csv").write_bytes(trial.DATA.encode())
        self.fp = source_packet.fingerprint(row_output.build(self.root, trial.SPEC))
        self.rows = [list(r.values()) for r in trial.expected("inventory")]

    def decode(self, rows, spec=trial.SPEC):
        return row_output.unpack(self.root, spec, self.fp, json.dumps(rows))

    def test_roundtrip(self):
        self.assertEqual(self.decode(self.rows), trial.expected("inventory"))
        self.assertEqual(trial.prompt(self.root, "control", "packet"),
                         trial.prompt(self.root, "control", "rows"))

    def test_order_count_width_types(self):
        for rows in (self.rows[::-1], self.rows[:-1], self.rows + self.rows, {},
                     [self.rows[0]] * 8, [["A"]] + self.rows[1:]):
            with self.assertRaises(ValueError):
                self.decode(rows)
        for i, bad in enumerate([1, None, True, 0, 0]):
            rows = [r[:] for r in self.rows]
            rows[0][i] = bad
            with self.assertRaises(ValueError):
                self.decode(rows)

    def test_contract(self):
        for change in (dict(ids=["A", "A"]), dict(columns=[["id", "text"]]),
                       dict(columns=trial.COLUMNS * 2), dict(columns=[["a", "float"]]),
                       dict(task="x" * 8192), dict(files=["../other"]), dict(extra=True)):
            with self.assertRaises(ValueError):
                row_output.build(self.root, trial.SPEC | change)

    def test_drift(self):
        with self.assertRaises(ValueError):
            self.decode(self.rows, trial.SPEC | dict(task="new"))
        (self.root / "stock.csv").write_text("new")
        with self.assertRaises(ValueError):
            self.decode(self.rows)

    def trace(self, answer, tid):
        events = [dict(type="thread.started", thread_id=tid), dict(type="turn.started"),
                  dict(type="item.completed", item=dict(id="a", type="agent_message",
                                                       phase="final_answer", text=json.dumps(answer))),
                  dict(type="turn.completed", usage=dict(input_tokens=20, cached_input_tokens=5,
                                                         output_tokens=10))]
        return "\n".join(map(json.dumps, events)).encode()

    def test_semantic_error(self):
        self.rows[0][2] += 1
        with self.assertRaises(ValueError):
            trial.score(self.root, "inventory", "rows", self.fp, self.trace(self.rows, "t"), set())

    def test_aggregate_and_replay(self):
        for n in (1, 2):
            for case in trial.CASES:
                for mode in trial.MODES:
                    path = self.root / f"{n}-{case}-{mode}"
                    path.mkdir()
                    (path / "stock.csv").write_bytes(trial.DATA.encode())
                    fp = source_packet.fingerprint(trial.prompt(path, case, mode))
                    path.with_suffix(".fp").write_text(fp)
                    answer = self.rows if case == "inventory" and mode == "rows" else trial.expected(case)
                    path.with_suffix(".jsonl").write_bytes(self.trace(answer, path.name))
        self.assertEqual(trial.compare(self.root)["rows"]["combined"],
                         dict(input=80, cached=20, uncached=60, output=40, total=120))
        path.with_suffix(".jsonl").write_bytes(self.trace(answer, "1-control-rows"))
        with self.assertRaises(ValueError):
            trial.compare(self.root)
