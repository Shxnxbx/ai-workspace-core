"""Compare two single-turn CLI traces or aggregate a series of successful traces."""
import argparse
import json
from pathlib import Path

def parse_trace(path, expected=None):
    return parse_data(Path(path).read_bytes(), expected)

def records(raw):
    """JSONL uses LF (including CRLF), not Unicode separators in JSON strings."""
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return (line for line in raw.decode(encoding).split("\n") if line.strip(" \t\r"))


def parse_data(raw, expected=None):
    completed = []
    messages = []
    for line in records(raw):
        event = json.loads(line)
        if not isinstance(event, dict):
            raise ValueError("Invalid trace event")
        kind = event.get("type")
        if kind in {"error", "turn.failed"}:
            raise ValueError("Trace reports a failed execution")
        if kind == "turn.completed":
            completed.append(event.get("usage"))
        if kind == "item.completed":
            item = event.get("item")
            if isinstance(item, dict) and item.get("type") == "agent_message":
                messages.append(item.get("text"))
    if len(completed) != 1 or not isinstance(completed[0], dict):
        raise ValueError("Expected exactly one completed turn with usage")
    usage = completed[0]
    def count(key, required=True):
        value = usage.get(key)
        if value is None and not required:
            return None
        if type(value) is not int or value < 0:
            raise ValueError(f"Invalid or missing {key}")
        return value
    input_tokens = count("input_tokens")
    output_tokens = count("output_tokens")
    cached = count("cached_input_tokens", False)
    if cached is not None and cached > input_tokens:
        raise ValueError("Cached input exceeds total input")
    if expected is not None and (not messages or not isinstance(messages[-1], str)
                                 or messages[-1].strip() != expected.strip()):
        raise ValueError("Final answer does not match the acceptance criterion")
    return {"input_tokens": input_tokens, "cached_input_tokens": cached,
            "uncached_input_tokens": None if cached is None else input_tokens - cached,
            "output_tokens": output_tokens, "total_input_plus_output": input_tokens + output_tokens,
            "exact_answer_checked": expected is not None}

def parse_series(raws):
    """Aggregate a one-pass iterable. Unknown cache usage remains unknown."""
    turns = inputs = outputs = cached = 0
    for raw in raws:
        counts = parse_data(raw)
        turns += 1
        inputs += counts["input_tokens"]
        outputs += counts["output_tokens"]
        value = counts["cached_input_tokens"]
        cached = None if cached is None or value is None else cached + value
    if not turns:
        raise ValueError("Empty series")
    return dict(turns=turns, input_tokens=inputs, output_tokens=outputs,
                cached_input_tokens=cached, total_input_plus_output=inputs + outputs,
                uncached_input_tokens=None if cached is None else inputs - cached)


def summarize(data):
    return parse_series(data)["uncached_input_tokens"]


def compare(before, after, expected=None):
    a, b = parse_trace(before, expected), parse_trace(after, expected)
    total = a["total_input_plus_output"]
    saved = total - b["total_input_plus_output"]
    return {"before": a, "after": b, "total_tokens_saved": saved,
            "percent_total_tokens_saved": round(100 * saved / total, 2) if total else None,
            "scope": "reported input plus output; not billable cost or Plus allowance"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--series", nargs="+", type=Path)
    parser.add_argument("--expect")
    args = parser.parse_args()
    try:
        if args.series:
            if args.before or args.after or args.expect is not None:
                parser.error("--series cannot be combined with comparison options")
            paths = [p.resolve(strict=True) for p in args.series]
            if len(set(paths)) != len(paths):
                parser.error("Repeated trace path")
            result = parse_series(p.read_bytes() for p in paths)
        else:
            if not args.before or not args.after:
                parser.error("Provide --before and --after or --series")
            result = compare(args.before, args.after, args.expect)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")

if __name__ == "__main__":
    main()
