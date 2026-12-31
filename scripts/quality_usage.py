"""Compare measured usage only after equivalent synthetic quality checks pass."""
import argparse
import json
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

if __package__:
    from . import evaluate, source_packet
else:
    import evaluate
    import source_packet


def require(value):
    if not value:
        raise ValueError("Incomplete, failed or mismatched comparison")


def usage(report):
    u = report["usage"]
    i, c, o = (u[k] for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
    require(all(type(v) is int and v >= 0 for v in (i, c, o)) and c <= i and i + o > 0)
    for key, value in (("total_input_plus_output", i + o), ("uncached_input_tokens", i - c)):
        if key in u:
            require(type(u[key]) is int and u[key] == value)
    seconds = report["seconds"]
    require(type(seconds) in (float, int) and math.isfinite(seconds) and seconds >= 0)
    return dict(total=i + o, input=i, uncached=i - c, cached=c, output=o, seconds=seconds)


def compare(before, after):
    require(before["variant"] == "before" and after["variant"] == "after")
    require(before["trace_id"] != after["trace_id"])
    require(before["settings"] == after["settings"])
    settings = before["settings"]
    require(isinstance(settings, dict) and all(isinstance(settings.get(k), str) and settings[k].strip()
            for k in ("model", "effort", "sandbox", "cli", "instructions")))
    require(settings["sandbox"] == "read-only")
    for item in (before, after):
        require(re.fullmatch("[0-9a-f]{64}", item["trace_id"]))
        require(item["passed"] is True and type(item["revision"]) is int)
        case = evaluate.require_case(item["case"])
        require(not case["mutable"])
        source_packet.check(source_packet.render(case["files"]), item["fingerprint"])
        require(type(item["commands"]) is int and item["commands"] >= 0)
        require(re.fullmatch("[0-9a-f]{64}", item["fingerprint"]))
        require(evaluate.compare(item, item)["quality_gate"] == "pass")
    require(before["fingerprint"] == after["fingerprint"])
    require(evaluate.compare(before, after)["quality_gate"] == "pass")
    require(evaluate.compare(after, before)["quality_gate"] == "pass")
    old, new = usage(before), usage(after)
    return {"case": after["case"], "quality": "pass", "before": old, "after": new,
            "saved": {k: round(old[k] - new[k], 4) for k in old},
            "total_percent_saved": round(100 * (old["total"] - new["total"]) / old["total"], 2),
            "scope": "Reported pair only. Check run settings and coverage independently. Not cost."}


def exact_json(message):
    def reject_constant(value):
        raise ValueError("Non-finite number")

    try:
        return json.loads(message, object_pairs_hook=unique, parse_float=Decimal,
                          parse_constant=reject_constant)
    except InvalidOperation as error:
        raise ValueError("Invalid decimal") from error


def unique(items):
    result = dict(items)
    require(len(items) == len(result))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        pair = [json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
                for p in (args.before, args.after)]
        print(json.dumps(compare(*pair), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        parser.exit(1, "Comparison blocked. Check inputs, usage and quality evidence.\n")
