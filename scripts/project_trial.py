"""Offline accounting for direct and adaptive deliveries. Never runs supplied code."""
import json

if __package__:
    from . import adaptive, packet_trial, quality_usage, source_packet
else:
    import adaptive, packet_trial, quality_usage, source_packet


require = quality_usage.require


def prompt(contract, decision):
    require(isinstance(contract, str) and contract.strip())
    require(decision.route in ("direct", "focused", "review", "repair"))
    return contract + ("\n" + decision.instruction if decision.instruction else "")


def score(baseline, mode, facts, attempts, *, seen, interventions):
    """Score one initial delivery and at most one evidence-based revision."""
    require(mode in ("direct", "adaptive"))
    require(type(interventions) is int and interventions >= 0)
    require(isinstance(attempts, list) and 1 <= len(attempts) <= 2)
    require(not facts.get("failed") and not facts.get("repairs"))
    require(not facts["high_impact"])
    route = adaptive.decide(**facts)
    require(route.route in ("direct", "focused", "review"))
    if mode == "direct":
        route = adaptive.Decision("direct")
    ids, totals, prior, history, previous_files = set(), {}, None, [], {}

    def measure(record, text):
        require(record["settings"] == baseline.settings)
        source_packet.check(text, record["prompt"])
        message, counts, _, tid = packet_trial.trace_result(record["trace"], tool_free=True)
        require(tid not in seen and tid not in ids)
        ids.add(tid)
        usage = quality_usage.usage(dict(usage=counts, seconds=record["seconds"]))
        require(usage["seconds"] > 0 and usage["output"] > 0)
        for k, v in usage.items():
            totals[k] = totals.get(k, 0) + v
        return json.loads(message, object_pairs_hook=quality_usage.unique)

    for index, attempt in enumerate(attempts):
        if index:
            require(not all(prior.values()))
            decision = adaptive.decide(**dict(facts, failed=True))
            if mode == "direct":
                decision = adaptive.Decision("direct")
            text = prompt(baseline.contract, decision) + "\n" + attempt["feedback"]
            require(attempt["feedback"].strip())
        else:
            text = prompt(baseline.contract, route)
        result = measure(attempt["build"], text)
        if index:
            require(isinstance(result, dict) and result and result.keys() <= previous_files.keys())
            result = previous_files | result
        files = attempt["files"]
        require(isinstance(files, dict) and files and all(isinstance(k, str) and k.strip()
                and isinstance(v, str) and v.strip() for k, v in files.items()))
        require(result == files)
        previous_files = result.copy()
        audit = attempt.get("review")
        require((audit is not None) == route.needs_review)
        if audit is not None:
            query = adaptive.review_prompt(baseline.contract, json.dumps(result, ensure_ascii=False))
            response = measure(audit, query)
            require(isinstance(response, dict) and set(response) == {"findings"}
                    and isinstance(response["findings"], list))
            require(all(isinstance(f, dict) and set(f) == {"input", "expected", "reason"}
                        and isinstance(f["reason"], str) and f["reason"].strip()
                        for f in response["findings"]))
            require(attempt.get("findings_checked") is True)
            if response["findings"]:
                require(type(attempt.get("unresolved")) is bool)
        checks = attempt["checks"]
        require(isinstance(checks, dict) and checks and all(
            isinstance(k, str) and k and type(v) is bool for k, v in checks.items()))
        require(prior is None or checks.keys() == prior.keys())
        if audit is not None and response["findings"] and attempt["unresolved"]:
            require(not all(checks.values()))
        prior = checks.copy()
        history.append(prior)
    seen.update(ids)
    facts_id = source_packet.fingerprint(json.dumps(facts, sort_keys=True))
    return dict(baseline=baseline.identity, facts=facts_id, mode=mode, route=route.route, history=history,
                sessions=sorted(ids), usage=totals, interventions=interventions,
                rework=len(history)-1, complete=all(prior.values()),
                autonomous=all(prior.values()) and interventions == 0)


def compare(direct, candidate):
    require(direct["mode"] == "direct" and candidate["mode"] == "adaptive")
    require(direct["baseline"] == candidate["baseline"])
    require(direct["facts"] == candidate["facts"])
    require(set(direct["sessions"]).isdisjoint(candidate["sessions"]))
    require(direct["history"][-1].keys() == candidate["history"][-1].keys())
    exact = direct["complete"] and candidate["complete"]
    return dict(both_complete=exact, delta={k: candidate["usage"][k] - v
                for k, v in direct["usage"].items()} if exact else None)
