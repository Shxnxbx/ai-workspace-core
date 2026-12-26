"""Advisory dispatch only. No sessions, permissions, files or configuration changes."""
import json
import sys
from decimal import Decimal

if __package__:
    from . import direct_trial, evaluate, focus, quality_usage, team
else:
    import direct_trial, evaluate, focus, quality_usage, team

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


def plan(facts, *, self_contained=False, isolated=False, idle=None,
         questions=None, shared_read_only=False, operation=None):
    """Apply cost reductions only after the normal team and review gates."""
    require(all(type(v) is bool for v in (self_contained, isolated, shared_read_only)))
    result = team.compose(**facts)
    result.update(reuse={}, cli=[], packet=None)
    if result["action"] not in ("direct", "delegate") or result["reconcile"]:
        return result
    if result["pending_review"] or facts["active"] or isolated or not self_contained:
        return result
    if not facts["complete"] or facts.get("linked") or facts.get("failed"):
        return result
    if result["action"] == "direct":
        if operation is not None:
            require(operation in ("equal", "count", "sum_integers"))
            result.update(action="deterministic", operation=operation)
        return result
    if result["start"] != ["researcher"] or facts.get("parallel"):
        return result
    if questions is not None:
        result["packet"] = direct_trial.bundle(questions, shared_read_only=shared_read_only)
    if idle is not None:
        require(isinstance(idle, dict))
        if (idle.get("role") == "researcher" and idle.get("task") == facts["task"]
                and idle.get("revision") == facts["revision"] and idle.get("authorized") is True
                and idle.get("idle") is True and idle.get("compatible") is True
                and idle.get("cheaper") is True and team.label(idle.get("id"))):
            result.update(start=[], reuse={"researcher": idle["id"]})
            return result
    flags = focus.options({"source": "provided", "operation": "read"}, [], self_contained=True)
    if flags:
        result["cli"] = flags + ["--disable", "plugins", "--disable", "shell_tool"]
    return result


if __name__ == "__main__":
    data = json.load(sys.stdin, object_pairs_hook=quality_usage.unique, parse_float=Decimal)
    if "values" in data:
        output = deterministic(**data)
    else:
        output = plan(**data)
    print(json.dumps(output, allow_nan=False))
