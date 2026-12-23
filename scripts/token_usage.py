"""Compare token usage from two successful single-turn Codex exec --json traces."""
import argparse
import json
from pathlib import Path

def parse_trace(path, expected=None):
    return parse_data(Path(path).read_bytes(), expected)

def parse_data(raw, expected=None):
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    completed = []
    messages = []
    for line in raw.decode(encoding).splitlines():
        if not line.strip():
            continue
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

def compare(before, after, expected=None):
    a, b = parse_trace(before, expected), parse_trace(after, expected)
    total = a["total_input_plus_output"]
    saved = total - b["total_input_plus_output"]
    return {"before": a, "after": b, "total_tokens_saved": saved,
            "percent_total_tokens_saved": round(100 * saved / total, 2) if total else None,
            "scope": "reported input plus output; not billable cost or Plus allowance"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--expect")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.before, args.after, args.expect), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")

if __name__ == "__main__":
    main()
