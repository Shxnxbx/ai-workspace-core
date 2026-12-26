"""Resolve approved core capabilities offline, without interpreting their contents."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.27.0"
EXPECTED = {
    "migration_027": ("docs/MIGRATION_027.md", ()),
    "activation": ("docs/ACTIVATION.md", ("team",)),
    "team_trial": ("docs/TEAM_TRIAL.md", ()),
    "team": ("docs/TEAM.md", ()),
    "peer_reference": ("docs/PEER_REFERENCE.md", ()),
    "event_metrics": ("docs/EVENT_METRICS.md", ()),
    "agents_architecture": ("docs/AGENTS_ARCHITECTURE.md", ()),
    "autonomy": ("docs/AUTONOMY.md", ()),
    "background": ("docs/BACKGROUND.md", ()),
    "desktop_setup": ("docs/DESKTOP_SETUP.md", ()),
    "direct": ("docs/DIRECT.md", ()),
    "efficiency": ("docs/EFFICIENCY.md", ()),
    "evaluation": ("docs/EVALUATION.md", ()),
    "focus": ("docs/FOCUS.md", ()),
    "migration": ("docs/MIGRATION.md", ()),
    "multichat": ("docs/MULTICHAT.md", ()),
    "output": ("docs/OUTPUT.md", ()),
    "pointers": ("docs/POINTERS.md", ()),
    "release_011": ("docs/RELEASE_011.md", ()),
    "uncached": ("docs/UNCACHED.md", ()),
    "verification": ("docs/VERIFIER.md", ()),
    "bootstrap": ("docs/BOOTSTRAP.md", ()),
    "change": ("playbooks/change.md", ()),
    "review": ("playbooks/review.md", ()),
    "research": ("playbooks/research.md", ()),
    "implementer": ("agents/implementer.toml", ()),
    "researcher": ("agents/researcher.toml", ()),
    "critical_reviewer": ("agents/critical_reviewer.toml", ()),
    "verifier": ("agents/verifier.toml", ()),
    "continuity": ("docs/CONTINUITY.md", ()),
    "engineering": ("docs/ENGINEERING.md", ()),
    "adaptive": ("docs/ADAPTIVE.md", ()),
    "tools": ("docs/TOOL_SELECTION.md", ()),
    "recovery": ("docs/FAILURE_RECOVERY.md", ()),
    "orchestration": ("docs/ORCHESTRATION.md", ()),
    "improvement": ("docs/SELF_IMPROVEMENT.md", ()),
    "peer": ("docs/PEER_CYCLE.md", ()),
    "events": ("docs/EVENTS.md", ("peer",)),
}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate manifest key")
    return result


def read(root, name):
    path = root / name
    if path.resolve(strict=True) != path or path.is_symlink() or not path.is_file():
        raise ValueError("Indirect or invalid pointer")
    return path.read_text(encoding="utf-8")


def resolve(keys, root=ROOT, *, version=VERSION):
    data = json.loads(read(root, "manifest.json"), object_pairs_hook=unique)
    if data["version"] != version:
        raise ValueError("Unexpected core version")
    index = data["routes"]
    result, active, done = {}, set(), set()

    def visit(key):
        if key in done:
            return
        if key in active or key not in index:
            raise ValueError("Unknown or cyclic capability: " + key)
        active.add(key)
        route = index[key]
        deps = route.get("requires", [])
        if not isinstance(deps, list) or EXPECTED.get(key) != (route["path"], tuple(deps)):
            raise ValueError("Unexpected capability mapping: " + key)
        for dep in deps:
            visit(dep)
        name = route["path"]
        if not re.fullmatch(r"(?:(?:docs|playbooks)/[\w-]+\.md|agents/[\w-]+\.toml)", name, re.ASCII):
            raise ValueError("Invalid pointer")
        if name not in result:
            result[name] = read(root, name)
        digest = hashlib.sha256(result[name].encode()).hexdigest()
        if not result[name].strip() or digest != route["sha256"]:
            raise ValueError("Changed module: " + name)
        active.remove(key)
        done.add(key)

    if not keys:
        raise ValueError("Specify a capability")
    for key in keys:
        visit(key)
    return result


def delivery(keys, *, context, loaded=(), root=ROOT):
    """Revalidate all dependencies, suppress only receipts from the same context."""
    if not isinstance(context, str) or not context.strip():
        raise ValueError("Missing session and revision scope")
    modules = resolve(keys, root)
    receipts = set(loaded)
    if any(not re.fullmatch("[0-9a-f]{64}", s) for s in receipts):
        raise ValueError("Invalid receipt")
    result = {}
    for path, body in modules.items():
        scope = json.dumps([str(root), VERSION, context, path, body], ensure_ascii=False)
        receipt = hashlib.sha256(scope.encode()).hexdigest()
        if receipt not in receipts:
            result[path] = {"receipt": receipt, "text": body}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+")
    parser.add_argument("--paths", action="store_true")
    parser.add_argument("--context")
    parser.add_argument("--loaded", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.context is not None or args.loaded:
            if args.paths:
                parser.error("--paths cannot issue receipts")
            output = json.dumps(delivery(args.keys, context=args.context, loaded=args.loaded),
                                ensure_ascii=False, separators=(",", ":"))
        else:
            modules = resolve(args.keys)
            output = "\n".join(modules if args.paths else modules.values())
        sys.stdout.buffer.write(output.encode("utf-8"))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError) as error:
        parser.error(str(error))
