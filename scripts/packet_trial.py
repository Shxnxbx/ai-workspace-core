"""Prepare a synthetic prompt or score one saved CLI trace. Never launch a model."""
import argparse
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


def score_trace(case, target, variant, trace, fingerprint, seconds, settings):
    trace = trace.resolve()
    if trace.is_relative_to(target.resolve()):
        raise ValueError("Keep traces outside the fixture")
    usage = token_usage.parse_trace(trace)
    raw = trace.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    events = [json.loads(line, object_pairs_hook=quality_usage.unique)
              for line in raw.decode(encoding).splitlines() if line.strip()]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    messages = [i["text"] for i in items if i["type"] == "agent_message" and i.get("phase") == "final_answer"]
    if (len(messages) != 1 or events[-1]["type"] != "turn.completed" or
            any(i["type"] in ("collab_tool_call", "sub_agent_activity", "file_change", "web_search") for i in items)):
        raise ValueError("Expected one completed, non-delegated read-only trial")
    commands = sum(i["type"] == "command_execution" for i in items)
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder) / "answer.json"
        answer.write_text(messages[0], encoding="utf8")
        return report(case, target, variant, fingerprint, answer, usage, seconds, commands, settings)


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
