"""Score completed sequential sessions against an explicit external quality protocol."""
if __package__:
    from . import packet_trial, quality_usage, token_usage, source_packet
else:
    import packet_trial, quality_usage, token_usage, source_packet

require = quality_usage.require
STAGES = ("diagnosis", "repair", "feature", "audit", "delivery")


def score(stages, *, baseline, interventions, rework, seen):
    """One real trace per stage. Additional measured attempts belong in rework."""
    require(isinstance(stages, list) and len(stages) == len(STAGES))
    require(stages[0]["artifact"] == source_packet.fingerprint(baseline.source))
    require(type(interventions) is int and interventions >= 0 and isinstance(rework, list))
    traces, ids, seconds = [], set(), 0
    checks = {}

    def record(raw, elapsed):
        nonlocal seconds
        _, counts, _, tid = packet_trial.trace_result(raw, tool_free=True)
        require(tid not in seen and tid not in ids)
        quality_usage.usage(dict(usage=counts, seconds=elapsed))
        require(elapsed > 0 and counts["output_tokens"] > 0)
        traces.append(raw)
        ids.add(tid)
        seconds += elapsed

    for name, stage in zip(STAGES, stages):
        require(stage["name"] == name)
        tests = stage["checks"]
        require(isinstance(tests, dict) and tests and all(
            isinstance(k, str) and k.strip() and type(v) is bool for k, v in tests.items()))
        checks[name] = dict(tests)
        record(stage["trace"], stage["seconds"])
    for extra in rework:
        record(extra["trace"], extra["seconds"])
    require(checks["repair"].keys() < checks["feature"].keys() < checks["delivery"].keys())
    lost = {new: sorted(k for k, ok in checks[old].items() if ok and not checks[new][k])
            for old, new in (("repair", "feature"), ("feature", "delivery"))}
    passed = {key: sum(values.values()) for key, values in checks.items()}
    complete = all(checks["delivery"].values())
    exact = all(all(v.values()) for v in checks.values())
    usage = token_usage.parse_series(traces)
    seen.update(ids)
    return dict(baseline=baseline.identity, sessions=sorted(ids), passed=passed, checks=checks, lost=lost, delivery=complete,
                autonomous=complete and interventions == 0,
                first_pass=exact and not rework and interventions == 0,
                interventions=interventions, rework=len(rework), seconds=seconds, usage=usage)


def compare(direct, guided):
    """Compare only like-for-like contracts. Expose quality before savings."""
    require(direct["baseline"] == guided["baseline"])
    require(set(direct["sessions"]).isdisjoint(guided["sessions"]))
    require(all(direct["checks"][k].keys() == guided["checks"][k].keys() for k in STAGES))
    exact = all(a["passed"][k] == len(a["checks"][k])
                for a in (direct, guided) for k in STAGES)
    return dict(direct=direct, guided=guided, both_exact=exact,
                tokens_saved=(direct["usage"]["total_input_plus_output"] -
                              guided["usage"]["total_input_plus_output"]) if exact else None)
