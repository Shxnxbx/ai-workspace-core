"""Prepare a synthetic prompt or score one saved CLI trace. Never launch a model."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import evaluate, source_packet, quality_usage, token_usage
else:
    import evaluate, source_packet, quality_usage, token_usage


def prepare(case, target, variant):
    if case["mutable"] or variant not in ("before", "after"):
        raise ValueError("Only read-only cases are supported")
    files = list(case["files"])
    prompt = evaluate.prepare(case, target)
    prompt += (" Solo puedes consultar los siguientes archivos de este caso: " + ", ".join(files)
               + ". Sin red ni delegación. Devuelve únicamente el objeto JSON solicitado, sin Markdown ni campos adicionales.")
    body = source_packet.packet(target, files)
    return dict(prompt=prompt if variant == "before" else prompt + "\n" + body,
                fingerprint=source_packet.fingerprint(body))


def report(case, target, variant, fingerprint, answer, usage, seconds, commands, settings):
    if case["mutable"] or target.is_symlink() or not evaluate.scope_ok(case, target):
        raise ValueError("Unexpected case or workspace")
    source_packet.check(source_packet.packet(target, case["files"]), fingerprint)
    json.loads(answer.read_text(encoding="utf-8-sig"), object_pairs_hook=quality_usage.unique)
    result = evaluate.score(case, target, answer)
    result.update(variant=variant, fingerprint=fingerprint, usage=usage, seconds=seconds,
                  commands=commands, settings=settings)
    quality_usage.usage(result)
    return result


def trace_result(raw, *, tool_free=False):
    usage = token_usage.parse_data(raw)
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    events = [json.loads(line, object_pairs_hook=quality_usage.unique)
              for line in raw.decode(encoding).splitlines() if line.strip()]
    if ([e["type"] for e in events if e["type"] in ("thread.started", "turn.started", "turn.completed")]
            != ["thread.started", "turn.started", "turn.completed"] or
            events[0]["type"] != "thread.started" or not events[0].get("thread_id")):
        raise ValueError("Missing or repeated thread or turn")
    pending, closed = set(), set()
    started = False
    items = []
    for event in events:
        kind = event["type"]
        if kind == "turn.started":
            started = True
        if kind in ("thread.started", "turn.started", "turn.completed"):
            continue
        if kind not in ("item.started", "item.updated", "item.completed"):
            raise ValueError("Unexpected event")
        item = event["item"]
        category = item["type"]
        if tool_free and category not in ("agent_message", "reasoning", "error"):
            raise ValueError("Unexpected tool in a self-contained trial")
        if not started and category != "error":
            raise ValueError("Item before turn")
        if category not in ("agent_message", "reasoning", "command_execution", "tool_call", "error"):
            raise ValueError("Unsupported tool or delegated trial")
        if category == "error" and item.get("severity") != "warning":
            raise ValueError("Trial error")
        if category == "tool_call" and item.get("tool") != "exec":
            raise ValueError("Unexpected tool")
        key = (item["id"], category)
        if key in closed or (kind == "item.updated" and key not in pending):
            raise ValueError("Unmatched or repeated item")
        if kind == "item.started":
            if key in pending:
                raise ValueError("Repeated start")
            pending.add(key)
        if kind == "item.completed":
            if category == "tool_call" and (key not in pending or item.get("status", "completed") != "completed"):
                raise ValueError("Incomplete or failed tool")
            if category == "command_execution" and (key not in pending or
                    item.get("status") != "completed" or type(item.get("exit_code")) is not int
                    or item["exit_code"] != 0):
                raise ValueError("Incomplete or failed command")
            pending.discard(key)
            closed.add(key)
            items.append(item)
    messages = [i["text"] for i in items if i["type"] == "agent_message" and i.get("phase") == "final_answer"]
    if pending or len(messages) != 1 or events[-1]["type"] != "turn.completed":
        raise ValueError("Expected one completed, non-delegated read-only trial")
    commands = sum(i["type"] == "command_execution" for i in items)
    return messages[0], usage, commands, hashlib.sha256(events[0]["thread_id"].encode()).hexdigest()


def score_trace(case, target, variant, trace, fingerprint, seconds, settings):
    trace = trace.resolve()
    if trace.is_relative_to(target.resolve()):
        raise ValueError("Keep traces outside the fixture")
    message, usage, commands, trace_id = trace_result(trace.read_bytes())
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder) / "answer.json"
        answer.write_text(message, encoding="utf8")
        result = report(case, target, variant, fingerprint, answer, usage, seconds, commands, settings)
        result["trace_id"] = trace_id
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("workspace", type=Path)
    parser.add_argument("variant", choices=("before", "after"))
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--fingerprint")
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--settings", type=Path)
    args = parser.parse_args()
    try:
        c = evaluate.require_case(args.case)
        if args.trace is None and not any(v is not None for v in (args.fingerprint, args.seconds, args.settings)):
            result = prepare(c, args.workspace, args.variant)
        else:
            if None in (args.trace, args.fingerprint, args.seconds, args.settings):
                parser.error("Provide trace, fingerprint, seconds and settings together")
            config = json.loads(args.settings.read_text(encoding="utf-8-sig"), object_pairs_hook=quality_usage.unique)
            result = score_trace(c, args.workspace, args.variant, args.trace, args.fingerprint, args.seconds, config)
        print(json.dumps(result))
        if not result.get("passed", True):
            sys.exit(1)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        parser.exit(1, "Trial rejected. Check inputs and trace.\n")
