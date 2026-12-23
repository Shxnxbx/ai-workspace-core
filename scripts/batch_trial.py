"""Offline comparison of separate 0.14 packets and one shared synthetic batch."""
import argparse
import json
from pathlib import Path
import sys

if __package__:
    from . import evaluate, packet_trial, quality_usage, read_batch, source_packet
else:
    import evaluate, packet_trial, quality_usage, read_batch, source_packet

CASES = ("lookup", "audit", "missing-data")
RUNS = (*CASES, "batch")
require = read_batch.require


def specification():
    jobs, files = [], {}
    for key in CASES:
        case = evaluate.require_case(key)
        require(not case["mutable"] and not files.keys() & case["files"].keys())
        files.update(case["files"])
        jobs.append(dict(id=key, question=case["prompt"], files=list(case["files"]), shareable=True))
    return dict(mode="shared-read-only", jobs=jobs), dict(files=files, mutable=[])


def prepare(root):
    manifest, fixture = specification()
    root.mkdir()
    prompts = {key: packet_trial.prepare(evaluate.require_case(key), root / key, "after")["prompt"]
               for key in CASES}
    evaluate.prepare(fixture | {"prompt": ""}, root / "batch")
    prompts["batch"] = read_batch.build(root / "batch", manifest)
    return prompts


def compare(root, settings):
    manifest, fixture = specification()
    require(set(settings) == set(RUNS))
    config = settings["batch"]
    require(isinstance(config, dict) and all(isinstance(config.get(k), str) and config[k].strip()
            for k in ("model", "effort", "sandbox", "cli", "instructions")))
    require(config["sandbox"] == "read-only" and all(c == config for c in settings.values()))
    require(evaluate.scope_ok(fixture, root / "batch"))
    ids, outputs, usage = set(), {}, {}
    for key in RUNS:
        trace = root / (key + ".jsonl")
        require(not trace.is_symlink() and trace.is_file())
        message, counts, commands, tid = packet_trial.trace_result(trace.read_bytes(), tool_free=True)
        require(tid not in ids and commands == 0)
        ids.add(tid)
        outputs[key] = message
        usage[key] = quality_usage.usage(dict(usage=counts, seconds=0))
        del usage[key]["seconds"]
    expected = read_batch.format_prompt(
        {job["id"]: {"question": job["question"], "files": job["files"]} for job in manifest["jobs"]},
        fixture["files"])
    grouped = read_batch.unpack(root / "batch", manifest, source_packet.fingerprint(expected), outputs["batch"])
    for key in CASES:
        case = evaluate.require_case(key)
        require(evaluate.scope_ok(case, root / key))
        single = json.loads(outputs[key], object_pairs_hook=quality_usage.unique)
        require(evaluate.answer_ok(single, case["answer"]) and evaluate.answer_ok(grouped[key], case["answer"]))
    before = {k: sum(usage[name][k] for name in CASES) for k in usage["batch"]}
    after = usage["batch"]
    return dict(quality="pass", cases=CASES, before=before, after=after,
                saved={k: before[k] - after[k] for k in before},
                uncached_percent_saved=(round(100 * (before["uncached"] - after["uncached"]) /
                                              before["uncached"], 2) if before["uncached"] else None),
                scope="Synthetic runs only. Verify settings, trace provenance and retries independently.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "compare"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            result = prepare(args.root)
        else:
            settings = json.loads((args.root / "settings.json").read_text(encoding="utf-8-sig"),
                                  object_pairs_hook=quality_usage.unique)
            result = compare(args.root, settings)
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError, AttributeError, OverflowError, RuntimeError):
        sys.exit("Trial unavailable. Check traces, answers, settings and fixture scope.")
