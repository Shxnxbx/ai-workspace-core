from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
from contextlib import chdir
from pathlib import Path
import tempfile
import unittest

from scripts.chat_tasks import run


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "tasks.db"
        run(self.db, "init", actor="lead")
        self.act("new")

    def act(self, action, version=None, actor="lead", chat="desk", task="a", **kw):
        defaults = dict(goal="goal", scope="only fixture", criteria="tests", base="r1",
                        owner="dev", to="worker", next="step")
        return run(self.db, action, task, version=version, actor=actor, chat=chat, **(defaults | kw))

    def start(self):
        self.act("assign", 1)
        self.act("accept", 2, "dev", "worker")

    def submit(self):
        self.start()
        self.act("submit", 3, "dev", "worker", revision="r2", evidence="command and result")

    def test_isolation(self):
        with self.assertRaises(FileExistsError):
            run(self.db, "init", actor="other")
        with chdir(self.db.parent), self.assertRaises(ValueError):
            run(self.db, "list")
        self.assertEqual(len(run(self.db, "list")), 1)

    def test_receipt_under_legacy_encoding(self):
        self.submit()
        script = Path(__file__).resolve().parents[1] / "scripts/chat_tasks.py"
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(script), str(self.db), "verify", "a",
             "--actor", "qa", "--chat", "review", "--version", "4", "--revision", "r2",
             "--evidence", "revisado✓"], capture_output=True, check=True,
            env=os.environ | {"PYTHONIOENCODING": "cp1252"})
        receipt = json.loads(result.stdout.decode("ascii"))
        self.assertEqual(receipt["review"], "revisado✓")
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt, self.act("history")[-1])

    def test_review_and_dependencies(self):
        self.act("new", task="b", depends=["a"])
        with self.assertRaises(ValueError):
            self.act("assign", 1, task="b")
        self.submit()
        for actor, chat, revision in (("dev", "other", "r2"), ("other", "worker", "r2"),
                                      ("other", "independent", "old")):
            with self.assertRaises(ValueError):
                self.act("verify", 4, actor, chat, revision=revision, evidence="checked")
        self.act("verify", 4, "other", "independent", revision="r2", evidence="checked")
        self.act("assign", 1, task="b")
        self.assertEqual(len(self.act("history")), 5)
        with self.assertRaises(ValueError):
            self.act("cancel", 5, note="late")

    def test_return_invalidates_revision(self):
        self.submit()
        self.act("return", 4, "qa", "review", revision="r2", note="missing test")
        state = self.act("handoff")
        self.assertIsNone(state["revision"])
        self.assertIsNone(state["evidence"])
        self.assertEqual(state["progress"], "missing test")
        self.assertEqual(self.act("history")[-2]["revision"], "r2")
        self.act("submit", 5, "dev", "worker", revision="r3", evidence="new test")
        self.assertIsNone(self.act("handoff")["progress"])
        self.assertEqual(self.act("history")[-2]["progress"], "missing test")

    def test_reassignment(self):
        self.start()
        with self.assertRaises(ValueError):
            self.act("assign", 3)
        self.act("block", 3, "dev", "worker", note="waiting")
        self.act("assign", 4, owner="second", to="alternate")
        with self.assertRaises(ValueError):
            self.act("accept", 5, "dev", "worker")
        self.act("accept", 5, "second", "alternate")
        self.act("submit", 6, "second", "alternate", revision="r2", evidence="tests")
        with self.assertRaises(ValueError):
            self.act("verify", 7, "dev", "third", revision="r2", evidence="ok")
        self.assertEqual(self.act("handoff")["contributors"], ["dev", "second"])

    def test_race(self):
        def attempt(owner):
            try:
                self.act("assign", 1, owner=owner)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(attempt, ["alice", "bob"])), 1)
        self.assertEqual(len(self.act("history")), 2)

    def test_cancel(self):
        self.act("new", task="b", depends=["a"])
        with self.assertRaises(ValueError):
            self.act("cancel", 1, note="stop")
        self.act("cancel", 1, task="b", note="stop")
        self.act("cancel", 1, note="stop")
        self.assertEqual(self.act("handoff")["status"], "cancelled")

    def test_rollback(self):
        with self.assertRaises(ValueError):
            self.act("assign", 1, next=" ")
        self.assertEqual(self.act("handoff")["version"], 1)
        self.start()
        with self.assertRaises(ValueError):
            self.act("submit", 3, "dev", "worker", revision="r2", evidence="")
        self.assertEqual(self.act("handoff")["status"], "active")
