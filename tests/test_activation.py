import json
import unittest
from decimal import Decimal
from itertools import product

from scripts import activation, direct_trial, team, team_trial, resolve


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.facts = dict(task="p/t", revision="r", authorized=True, complete=True,
                          checked=False, available=sorted(team.ROLES), active={}, question=True)
        self.idle = dict(task="p/t", revision="r", role="researcher", authorized=True,
                         idle=True, compatible=True, cheaper=True, id="worker1",
                         comparison=dict(session="worker1", task="p/t", revision="r",
                                         fresh_tokens=100, resume_tokens=90, evidence="trace-pair"))
        self.tools = dict(request=dict(source="provided", operation="read"),
                          inventory=[], client_compatible=True)

    def plan(self, **kwargs):
        return activation.plan(self.facts, self_contained=True, **kwargs)

    def test_isolation_reconciles_every_active_role(self):
        for role, extra in [
                ("researcher", {}), ("implementer", dict(question=False, parallel=True)),
                ("critical_reviewer", dict(conflict=True, question=False)),
                ("verifier", dict(question=False, independent=True, checked=True))]:
            facts = self.facts | extra | dict(active={role: "old"}, pending_review=True)
            r = activation.plan(facts, isolated=True, self_contained=True, idle=self.idle)
            self.assertEqual((r["action"], r["reconcile"]), ("reconcile", [role]))
            self.assertTrue(r["pending_review"])
            self.assertFalse(any(r[k] for k in ("keep", "start", "reuse", "cli", "packet")))
            for flag, action in [({"authorized": False}, "stop"), ({"changed": True}, "recheck"),
                                 ({"available": []}, "blocked")]:
                self.assertEqual(activation.plan(facts | flag, isolated=True)["action"], action)

    def test_priority(self):
        for extra, action, roles in [
                (dict(complete=False), "gather", []),
                (dict(failed=True), "repair", []),
                (dict(failed=True, repairs=1), "delegate", ["critical_reviewer"]),
                (dict(conflict=True), "delegate", ["critical_reviewer"]),
                (dict(conflict=True, available=["researcher", "verifier"]), "blocked", []),
                (dict(disjoint=True, parallel=True), "delegate", ["researcher", "implementer"])]:
            r = activation.plan(self.facts | extra, self_contained=True, **self.tools)
            self.assertEqual((r["action"], r["start"]), (action, roles))
            self.assertFalse(r["cli"])
            if extra.get("conflict"):
                self.assertTrue(r["pending_review"])

    def test_review_requires_explicit_pass(self):
        facts = self.facts | dict(question=False, checked=True, pending_review=True)
        review = dict(task="p/t", revision="r", authors=["a"], reviewer="b", evidence="trace")
        for extra in [{}, dict(verdict="reject")]:
            result = team.compose(**facts, review=review | extra)
            self.assertTrue(result["pending_review"])
            self.assertNotEqual(result["action"], "finish")
        self.assertTrue(team.compose(**(facts | dict(pending_review=False)),
                                     review=review | dict(verdict="reject"))["pending_review"])
        review["verdict"] = "pass"
        self.assertEqual(team.compose(**facts, review=review)["action"], "finish")
        for extra in [dict(reviewer="A"), dict(revision="old"), dict(evidence="")]:
            with self.assertRaises(ValueError):
                team.compose(**facts, review=review | extra)

    def test_original_request_gates_every_route(self):
        requests = [
            (dict(source="account", operation="write"), "blocked"),
            (dict(source="provided", operation="read", high_stakes=True), "verification_required"),
            (dict(source="remote_repo", operation="read"), "unavailable"),
        ]
        for request, status in requests:
            for question, checked in product((False, True), repeat=2):
                facts = self.facts | dict(question=question, checked=checked)
                out = activation.plan(facts, operation="count", self_contained=True,
                                      **(self.tools | dict(request=request)))
                self.assertEqual((out["action"], out["tool_status"]), ("blocked", status))
                self.assertFalse(any(out[k] for k in ("start", "keep", "reuse", "cli", "packet")))
        active = self.facts | dict(active={"researcher":"R"}, pending_review=True)
        out = activation.plan(active, request=requests[0][0], isolated=True)
        self.assertEqual(out["reconcile"], ["researcher"])
        self.assertTrue(out["pending_review"])

    def test_verification_is_distinct_from_review(self):
        f = self.facts | dict(question=False, checked=True)
        req = dict(source="provided", operation="read", high_stakes=True)
        inv = [dict(id="external", provider="other", modes=["read"], available=True,
                    capabilities=["official_docs"], incremental_cost="none")]
        evidence = dict(task="p/t", revision="r", source="provided", operation="read",
                        primary="direct", tool="external", verdict="pass", evidence="trace")
        for key in evidence:
            r = activation.plan(f, request=req, inventory=inv, verification=evidence | {key: None})
            self.assertEqual(r["action"], "blocked")
        r = activation.plan(f, request=req, inventory=inv, verification=evidence)
        self.assertEqual(r["action"], "finish")
        r = activation.plan(f | dict(pending_review=True), request=req, inventory=inv,
                            verification=evidence)
        self.assertEqual(r["start"], ["verifier"])

    def test_rejection_survives_followup(self):
        f = self.facts | dict(checked=True)
        review = dict(task="p/t", revision="r", authors=["a"], reviewer="b",
                      evidence="trace", verdict="reject")
        rejected = team.compose(**f, review=review)
        self.assertEqual(rejected["action"], "repair")
        f.update(question=False, rejected_revision=rejected["rejected_revision"])
        for stale in (None, review | dict(verdict="pass")):
            r = team.compose(**f, review=stale, repairs=1)
            self.assertEqual(r["action"], "blocked")
            self.assertTrue(r["pending_review"])
            self.assertFalse(r["start"])
        f["revision"] = "r2"
        self.assertEqual(team.compose(**f)["start"], ["verifier"])
        done = team.compose(**f, review=review | dict(revision="r2", verdict="pass"))
        self.assertEqual((done["action"], done["rejected_revision"]), ("finish", None))

    def test_rejected_rollback(self):
        state = {}
        for revision, verdict in [("a","reject"), ("b","reject"), ("a","pass")]:
            review = dict(task="p/t", revision=revision, authors=["A"], reviewer="B",
                          evidence="trace", verdict=verdict)
            facts = self.facts | dict(question=False, checked=True, revision=revision)
            out = team.compose(**facts, **state, review=review)
            state = {k:out[k] for k in ("pending_review","rejected_revision","rejected_revisions")}
            self.assertTrue(out["pending_review"])
            self.assertEqual(out["action"], "repair")
        self.assertEqual(state["rejected_revisions"], ["a","b"])

    def test_verification_inventory_identity(self):
        req = dict(source="remote_repo", operation="read", high_stakes=True)
        tool = dict(id="git", provider="one", modes=["read"], available=True,
                    capabilities=["remote_git"], incremental_cost="none")
        alt = tool | dict(id="remote", provider="two", capabilities=["authenticated_git_cli"])
        for bad in (dict(id=" "), dict(provider=" "), dict(id=" remote"), dict(provider="one ")):
            with self.assertRaises(ValueError):
                activation.plan(self.facts, request=req, inventory=[tool,alt | bad])
        out = activation.plan(self.facts, request=req, inventory=[tool,alt | dict(provider="ONE")])
        self.assertEqual(out["action"], "blocked")
        for alias in ("direct", "DIRECT", "Direct"):
            shadow = alt | dict(id=alias, capabilities=["official_docs"])
            out = activation.plan(self.facts, request=req | dict(source="provided"), inventory=[shadow])
            self.assertEqual(out["action"], "blocked")

    def test_receipts_only_skip_identical_context(self):
        first = resolve.delivery(["team"], context="session@revision")
        key = first["docs/TEAM.md"]["receipt"]
        second = resolve.delivery(["activation"], context="session@revision", loaded=[key])
        self.assertEqual(list(second), ["docs/ACTIVATION.md"])
        self.assertEqual(len(resolve.delivery(["activation"], context="other", loaded=[key])), 2)
        self.assertEqual(len(resolve.delivery(["activation"], context="session@revision",
                                              loaded=["0"*64])), 2)
        with self.assertRaises(ValueError):
            resolve.delivery(["team"], context="", loaded=[key])
        self.assertEqual(team_trial.canonical({"b":1,"a":2}), '{"a": 2, "b": 1}')

    def test_matrix(self):
        keys = "authorized complete checked changed high_impact independent pending_review failed linked".split()
        count = 0
        for flags in product((False, True), repeat=9):
            facts = self.facts | dict(zip(keys, flags))
            for isolated, idle in product((False, True), (None, self.idle)):
                count += 1
                r = activation.plan(facts, self_contained=True, isolated=isolated, idle=idle,
                                    shared_read_only=True, questions=["a\ns", "b\ns"], **self.tools)
                eligible = flags[0] and flags[1] and not any(flags[3:]) and not isolated
                self.assertEqual(bool(r["packet"]), eligible)
                self.assertEqual(bool(r["cli"]), eligible and idle is None)
                self.assertEqual(bool(r["reuse"]), eligible and idle is not None)
                self.assertFalse(r["reuse"] and r["start"])
        self.assertEqual(count, 2048)

    def test_reuse_evidence(self):
        self.assertEqual(self.plan(idle=self.idle, **self.tools)["reuse"], {"researcher": "worker1"})
        for key in self.idle:
            self.assertFalse(self.plan(idle=self.idle | {key: None}, **self.tools)["reuse"])
        for extra in [dict(session="other"), dict(task="other"), dict(revision="old"),
                      dict(resume_tokens=100), dict(fresh_tokens=True), dict(resume_tokens=-1),
                      dict(evidence="")]:
            idle = self.idle | dict(comparison=self.idle["comparison"] | extra)
            self.assertFalse(self.plan(idle=idle, **self.tools)["reuse"])

    def test_tool_reduction(self):
        self.assertEqual(self.plan(**self.tools)["cli"][1::2], ["apps", "plugins", "shell_tool"])
        self.assertFalse(self.plan()["cli"])
        denied = self.plan(request=dict(authorized=False), idle=self.idle)
        self.assertEqual((denied["action"], denied["start"]), ("stop", []))
        for extra in [dict(client_compatible=False), dict(inventory=None),
                      dict(request=dict(source="local_repo", operation="read")),
                      dict(request=dict(source="provided", operation="read", high_stakes=True))]:
            r = self.plan(**(self.tools | extra), idle=self.idle,
                          questions=["a\ns", "b\ns"], shared_read_only=True)
            self.assertFalse(r["cli"] or r["reuse"] or r["packet"])

    def test_incompatible_batch_and_active_pair(self):
        for questions in [["a\nx", "b\ny"], ["a\nx", "a\nx"], ["a\nx"]]:
            with self.assertRaises(ValueError):
                self.plan(questions=questions, shared_read_only=True, **self.tools)
        pair = self.facts | dict(disjoint=True, parallel=True, active={"researcher": "old"})
        r = activation.plan(pair, isolated=True)
        self.assertEqual((r["start"], r["keep"], r["reconcile"]), ([], [], ["researcher"]))
        r = activation.plan(pair | dict(active={}, available=["researcher"]))
        self.assertEqual((r["action"], r["start"]), ("blocked", []))

    def test_operations(self):
        for op, values, expected in [("count", [1, 2], 2), ("sum_integers", [2, 3], 5),
                                     ("equal", [True, 1], False),
                                     ("equal", [Decimal("1.0"), Decimal("1.0000000000000001")], False)]:
            self.assertEqual(activation.deterministic(op, values), expected)
            r = activation.plan(self.facts | dict(question=False), self_contained=True, operation=op)
            self.assertEqual(r["action"], "deterministic")
        for op, values in [("other", []), ("sum_integers", [True]), ("equal", [1]),
                           ("count", [1.0]), ("count", [Decimal("NaN")])]:
            with self.assertRaises(ValueError):
                activation.deterministic(op, values)

    def test_decimal_scoring(self):
        for value, ok in [("1.0", True), ("1.0000000000000001", False), ("1", False),
                          ("true", False), ("NaN", False), ("Infinity", False), ("1.0,\"v\":1.0", False)]:
            message = '{"a":[{"v":' + value + '}]}'
            events = [dict(type="thread.started", thread_id="one"), dict(type="turn.started"),
                      dict(type="item.completed", item=dict(id="a", type="agent_message",
                           phase="final_answer", text=message)),
                      dict(type="turn.completed", usage=dict(input_tokens=10, cached_input_tokens=5,
                                                             output_tokens=2))]
            raw = "\n".join(map(json.dumps, events)).encode()
            expected = {"a": [{"v": Decimal("1.0")}]}
            self.assertEqual(direct_trial.measure(raw, 1, expected, set())["passed"], ok)
            if value in ("1.0", "1.0000000000000001"):
                rows = [{"central": dict(groups=["a"], trace=raw, start=0, end=1, settings="s")}]
                other = [{"central": rows[0]["central"] | dict(trace=raw.replace(b'"one"', b'"two"'))}]
                result = team_trial.compare("simple", [expected], rows, other, set())
                self.assertEqual(result["delta"] is not None, ok)
