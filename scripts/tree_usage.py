"""Reconcile explicit local Codex rollout JSONL logs, one fresh turn per thread."""
import argparse
import json
from pathlib import Path

KEYS = ("input_tokens", "cached_input_tokens", "output_tokens", "total_tokens")


def require(ok):
    if not ok:
        raise ValueError("Missing or inconsistent single-turn evidence")


def counters(data):
    result = {k: data[k] for k in KEYS}
    require(all(type(v) is int and v >= 0 for v in result.values()))
    require(result["cached_input_tokens"] <= result["input_tokens"])
    require(result["input_tokens"] + result["output_tokens"] == result["total_tokens"])
    return result


def read_trace(path):
    meta = turn = None
    done = False
    usage = dict.fromkeys(KEYS, 0)
    calls = 0
    pending, children, seen = {}, {}, set()
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            row = json.loads(line)
            kind, p = row["type"], row["payload"]
            event = p.get("type")
            if kind == "session_meta":
                require(meta is None and not turn and p["id"])
                meta = p
            elif kind == "event_msg":
                require(event not in ("turn_aborted", "error", "task_failed"))
                if event == "task_started":
                    require(meta and not turn and p["turn_id"])
                    turn = p["turn_id"]
                elif event == "task_complete":
                    require(turn and not done and turn == p["turn_id"] and calls)
                    done = True
                elif event == "token_count" and p.get("info") is not None:
                    require(turn and not done)
                    info = p["info"]
                    delta = counters(info["last_token_usage"])
                    usage = {k: usage[k] + delta[k] for k in KEYS}
                    require(usage == counters(info["total_token_usage"]))
                    calls += 1
            elif kind == "response_item" and event == "function_call":
                require(turn and not done and p["call_id"] and p["call_id"] not in seen)
                seen.add(p["call_id"])
                pending[p["call_id"]] = (p["name"], p["arguments"])
            elif kind == "response_item" and event == "function_call_output":
                require(not done and p["call_id"] in pending)
                tool, arguments = pending.pop(p["call_id"])
                if tool != "spawn_agent":
                    continue
                name = json.loads(p["output"])["task_name"]
                require(name and name not in children)
                children[name] = json.loads(arguments).get("agent_type")
    require(done and not pending)
    return meta, children, dict(calls=calls, **usage)


def aggregate(paths):
    (root, expected, parent), *others = map(read_trace, paths)
    require(root["source"] == "exec" and not root.get("parent_thread_id"))
    ids = {root["id"]}
    totals = parent.copy()
    for meta, nested, usage in others:
        require(not nested and meta["id"] not in ids and meta["parent_thread_id"] == root["id"])
        ids.add(meta["id"])
        name = meta["agent_path"]
        require(name in expected)
        role = expected.pop(name)
        require(not role or role == meta.get("agent_role"))
        totals = {k: totals[k] + usage[k] for k in totals}
    require(not expected)
    return dict(threads=len(ids), parent=parent, aggregate=totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    try:
        print(json.dumps(aggregate(parser.parse_args().logs), indent=2))
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        parser.exit(1, "Unsupported or incomplete traces. No aggregate reported.\n")
