from concurrent.futures import ThreadPoolExecutor
from contextlib import chdir
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from scripts import chat_relay as relay, chat_tasks


class RelayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "board.db"
        self.worker, self.reviewer = str(uuid4()), str(uuid4())
        chat_tasks.run(self.path, "init", actor="lead")
        chat_tasks.run(self.path, "new", "t", actor="lead", chat="desk", goal="g",
                       scope="s", criteria="c", base="r1", next="assign")
        chat_tasks.run(self.path, "assign", "t", actor="lead", chat="desk", version=1,
                       owner="analyst", to=self.worker, next="work")
        self.op("bind", version=2, worker=self.worker, reviewer=self.reviewer)

    def op(self, op, **args):
        return relay.operation(self.path, "t", op, **args)

    def send(self, version):
        job = self.op("claim", version=version)
        receipt = dict(version=version, destination=job["destination"],
                       ticket=job["ticket"], turn=str(uuid4()))
        self.op("begin", **receipt)
        self.op("sent", **receipt)
        return job, receipt

    def submit(self):
        job, receipt = self.send(2)
        reply = dict(ticket=job["ticket"], action="submit", evidence="unit test")
        result = self.op("receive", **receipt, reply=reply)
        self.assertEqual(result, dict(version=4, status="review"))
        return receipt["turn"]

    def test_roundtrip(self):
        revision = self.submit()
        job, receipt = self.send(4)
        self.assertEqual(job["destination"], self.reviewer)
        self.assertEqual(job["data"]["revision"], revision)
        reply = dict(ticket=job["ticket"], action="verify", evidence="checked", revision=revision)
        self.op("receive", **receipt, reply=reply)
        self.assertEqual(self.op("status")["status"], "verified")
        with self.assertRaises(ValueError):
            self.op("receive", **receipt, reply=reply)
        with self.assertRaises(ValueError):
            self.op("claim", version=5)

    def test_return_and_stale_review(self):
        revision = self.submit()
        job, receipt = self.send(4)
        reply = dict(ticket=job["ticket"], action="return", evidence="missing units", revision="old")
        with self.assertRaises(ValueError):
            self.op("receive", **receipt, reply=reply)
        self.op("receive", **receipt, reply=reply | dict(revision=revision))
        job = self.op("claim", version=5)
        self.assertEqual(job["data"]["progress"], "missing units")
        self.assertEqual(job["destination"], self.worker)

    def test_competing_dispatchers(self):
        def claim(_):
            try:
                self.op("claim", version=2)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(claim, range(2))), 1)
        self.assertEqual(self.op("status")["pending"], "reserved")

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            relay.parse_reply('{"action":"return","action":"verify"}')

    def test_pause_boundary(self):
        old = self.op("claim", version=2)
        self.op("pause", version=2)
        self.op("resume", version=2)
        new = self.op("claim", version=2)
        with self.assertRaises(ValueError):
            self.op("begin", version=2, destination=self.worker, ticket=old["ticket"])
        self.op("begin", version=2, destination=self.worker, ticket=new["ticket"])
        self.op("pause", version=2)
        self.op("resume", version=2)
        self.assertEqual(self.op("status")["pending"], "uncertain")
        self.assertEqual([x["event"] for x in self.op("log")],
                         ["bind", "claim", "pause", "released", "resume", "claim", "begin", "pause", "resume"])

    def test_reassignment_preserves_visibility(self):
        job, receipt = self.send(2)
        chat_tasks.run(self.path, "assign", "t", actor="lead", chat="desk", version=2,
                       owner="new", to=str(uuid4()), next="new task")
        status = self.op("status")
        self.assertFalse(status["routed"])
        self.assertEqual(status["pending"], "stale")
        self.assertEqual(status["turn"], receipt["turn"])
        with self.assertRaises(ValueError):
            self.op("claim", version=3)

    def test_wrong_recipient_and_invalid_reply(self):
        job, receipt = self.send(2)
        reply = dict(ticket=job["ticket"], action="submit", evidence="ok")
        for bad in (dict(turn=str(uuid4())), dict(destination=self.reviewer), dict(ticket="bad")):
            with self.assertRaises(ValueError):
                self.op("receive", **(receipt | bad), reply=reply)
        for bad in (dict(action="verify"), dict(ticket="bad"), dict(evidence=""), dict(extra="x")):
            with self.assertRaises(ValueError):
                self.op("receive", **receipt, reply=reply | bad)
        self.assertEqual(self.op("status")["version"], 2)

    def test_paused_watch(self):
        self.op("pause", version=2)
        values = []
        relay.watch(self.path, "t", 10, lambda value, **kw: values.append(json.loads(value)))
        self.assertTrue(values[0]["paused"])
        with self.assertRaises(ValueError):
            self.op("claim", version=2)
        self.op("resume", version=2)
        self.assertFalse(self.op("status")["paused"])

    def test_cancel_during_delivery(self):
        job, receipt = self.send(2)
        chat_tasks.run(self.path, "cancel", "t", actor="lead", chat="desk", version=2, note="stop")
        self.assertEqual(self.op("status")["pending"], "stale")
        with self.assertRaises(ValueError):
            self.op("receive", **receipt, reply=dict(ticket=job["ticket"], action="submit", evidence="ok"))

    def test_wrong_root_or_same_recipient(self):
        with chdir(self.path.parent), self.assertRaises(ValueError):
            self.op("status")
        with self.assertRaises(ValueError):
            self.op("bind", version=2, worker=self.worker, reviewer=self.worker)
        with self.assertRaises(ValueError):
            relay.watch(self.path, "t", 0)
