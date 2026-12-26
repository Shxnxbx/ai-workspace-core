"""Advisory dispatch only. No sessions, permissions, files or configuration changes."""
import json
import sys
from decimal import Decimal

if __package__:
    from . import direct_trial, evaluate, focus, quality_usage, select_tools, team
else:
    import direct_trial, evaluate, focus, quality_usage, select_tools, team

require = team.require


def check_json(value):
    if isinstance(value, Decimal):
        require(value.is_finite())
    elif type(value) is list:
        for item in value:
            check_json(item)
    elif type(value) is dict:
        for key, item in value.items():
            require(type(key) is str)
            check_json(item)
    else:
        require(value is None or type(value) in (str, bool, int))


def deterministic(operation, values):
    """Closed set of pure operations on already authorized JSON data."""
    require(isinstance(values, list))
    check_json(values)
    if operation == "count":
        return len(values)
    if operation == "sum_integers":
        require(all(type(x) is int for x in values))
        return sum(values)
    if operation == "equal":
        require(len(values) == 2)
        return evaluate.equal(*values)
    raise ValueError("Unsupported deterministic operation")


def cheaper_session(idle, facts):
    pair = idle.get("comparison")
    return (isinstance(pair, dict) and team.label(pair.get("evidence"))
            and pair.get("session") == idle["id"] and pair.get("task") == facts["task"]
            and pair.get("revision") == facts["revision"]
            and type(pair.get("fresh_tokens")) is int and type(pair.get("resume_tokens")) is int
            and 0 < pair["resume_tokens"] < pair["fresh_tokens"])


def plan(facts, *, self_contained=False, isolated=False, idle=None,
         questions=None, shared_read_only=False, operation=None,
         request=None, inventory=None, client_compatible=False, verification=None):
    """Apply cost reductions only after the normal team and review gates."""
    require(all(type(v) is bool for v in (self_contained, isolated, shared_read_only, client_compatible)))
    gate = None
    if request is not None:
        require(isinstance(request, dict))
        if request.get("authorized", True) is not True:
            facts = facts | {"authorized": False}
        elif facts["authorized"]:
            gate = select_tools.plan(request, [] if inventory is None else inventory)
    result = team.compose(**facts)
    result.update(reuse={}, cli=[], packet=None)
    if gate is not None:
        status = gate["status"]
        verified = (status == "planned_with_verification" and isinstance(verification, dict)
                    and verification.get("task") == facts["task"]
                    and verification.get("revision") == facts["revision"]
                    and verification.get("source") == request["source"]
                    and verification.get("operation") == request["operation"]
                    and verification.get("primary") == gate["primary"]
                    and verification.get("tool") == gate["verification"]
                    and verification.get("verdict") == "pass"
                    and team.label(verification.get("evidence")))
        if status != "planned" and not verified:
            result.update(tool_status=status, start=[], keep=[], reconcile=list(facts["active"]))
            if result["action"] not in ("stop", "recheck"):
                result["action"] = "blocked"
            if gate.get("verification_required"):
                result["verification_required"] = True
            return result
    if isolated and facts["active"]:
        if result["action"] not in ("stop", "recheck", "blocked"):
            result["action"] = "reconcile"
        result.update(start=[], keep=[], reconcile=list(facts["active"]))
        return result
    if result["action"] not in ("direct", "delegate") or result["reconcile"]:
        return result
    if result["pending_review"] or facts["active"] or isolated or not self_contained:
        return result
    if not facts["complete"] or facts.get("linked") or facts.get("failed"):
        return result
    if result["action"] == "direct":
        if operation is not None and (request is None or
                (request["operation"] == "read" and request["source"] in ("provided", "compute")
                 and not gate["verification_required"])):
            require(operation in ("equal", "count", "sum_integers"))
            result.update(action="deterministic", operation=operation)
        return result
    if result["start"] != ["researcher"] or facts.get("parallel"):
        return result
    if not client_compatible or request is None or inventory is None:
        return result
    flags = focus.options(request, inventory, self_contained=True)
    if not flags:
        return result
    if questions is not None:
        result["packet"] = direct_trial.bundle(questions, shared_read_only=shared_read_only)
    if idle is not None:
        require(isinstance(idle, dict))
        if (idle.get("role") == "researcher" and idle.get("task") == facts["task"]
                and idle.get("revision") == facts["revision"] and idle.get("authorized") is True
                and idle.get("idle") is True and idle.get("compatible") is True
                and idle.get("cheaper") is True and team.label(idle.get("id"))
                and cheaper_session(idle, facts)):
            result.update(start=[], reuse={"researcher": idle["id"]})
            return result
    result["cli"] = flags + ["--disable", "plugins", "--disable", "shell_tool"]
    return result


if __name__ == "__main__":
    data = quality_usage.exact_json(sys.stdin.read())
    if "values" in data:
        output = deterministic(**data)
    else:
        output = plan(**data)
    print(json.dumps(output, allow_nan=False))
