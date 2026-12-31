"""Score controlled paired regression-vector trials, without executing model output."""
import math
import json

if __package__:
    from . import evaluate, packet_trial, quality_usage
else:
    import evaluate
    import packet_trial
    import quality_usage

require = quality_usage.require
CENTRAL = ("central",)
PAIR = ("researcher", "implementer")
LAYOUT = {"simple": (CENTRAL,), "growth": (CENTRAL, ("researcher",)),
          "parallel": (PAIR,), "shrink": (PAIR, CENTRAL)}


def canonical(obj):
    """Compatibility for prior JSON callers only. Scoring uses strict equality."""
    return json.dumps(obj, sort_keys=True, allow_nan=False, ensure_ascii=True)


def compare(case, expected, direct, team, seen):
    """Expected contains a frozen key-to-vector map per stage, shared by both arms."""
    layout = LAYOUT[case]
    require(len(expected) == len(direct) == len(team) == len(layout))
    settings = None
    ids = set()
    reports = {}
    for mode, stages in (("direct", direct), ("team", team)):
        totals = dict(total=0, input=0, cached=0, uncached=0, output=0)
        passed = checks = sessions = 0
        wall = 0
        first = None
        previous = None
        for roles, oracle, rows in zip(layout, expected, stages):
            require(isinstance(oracle, dict) and oracle and isinstance(rows, dict))
            require(set(rows) == set(roles if mode == "team" else CENTRAL))
            starts, ends, outputs = [], [], {}
            groups = list(oracle)
            if len(rows) > 1:
                require(len(groups) == len(roles))
            for role, row in rows.items():
                assigned = groups if len(rows) == 1 else [groups[roles.index(role)]]
                require(row["groups"] == assigned)
                require(isinstance(row["settings"], str) and row["settings"].strip())
                if settings is None:
                    settings = row["settings"]
                require(settings == row["settings"])
                start, end = row["start"], row["end"]
                require(all(type(t) in (float, int) and math.isfinite(t) for t in (start, end)))
                require(end > start and (previous is None or start >= previous))
                starts.append(start)
                ends.append(end)
                message, usage, _, tid = packet_trial.trace_result(row["trace"], tool_free=True)
                require(tid not in seen and tid not in ids)
                ids.add(tid)
                sessions += 1
                counters = quality_usage.usage(dict(usage=usage, seconds=end-start))
                for key in totals:
                    totals[key] += counters[key]
                result = quality_usage.exact_json(message)
                require(isinstance(result, dict) and result and not (result.keys() & outputs.keys()))
                require(set(result) == set(assigned))
                outputs.update(result)
            require(max(starts) < min(ends))
            if first is None:
                first = min(starts)
            previous = max(ends)
            wall += previous - min(starts)
            require(outputs.keys() == oracle.keys())
            for key, vectors in oracle.items():
                require(isinstance(vectors, list) and vectors)
                actual = outputs[key]
                require(isinstance(actual, list) and len(actual) == len(vectors))
                checks += len(vectors)
                passed += sum(evaluate.equal(a, b) for a, b in zip(actual, vectors))
        reports[mode] = dict(**totals, seconds=round(previous-first, 3),
                             stage_seconds=round(wall, 3), sessions=sessions,
                             passed=passed, checks=checks)
    seen.update(ids)
    ok = all(r["passed"] == r["checks"] for r in reports.values())
    reports["delta"] = ({k: round(reports["team"][k]-reports["direct"][k], 3)
                         for k in ("total", "uncached", "output", "seconds")} if ok else None)
    return reports
