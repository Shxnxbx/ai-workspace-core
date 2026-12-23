"""Trusted checks outside agent workspace. Execute reviewed solution only."""
import importlib.util
import json
from pathlib import Path
import sys

def load(path):
    spec = importlib.util.spec_from_file_location("candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def check(name, fn):
    try:
        return {"id": name, "pass": bool(fn())}
    except Exception:
        return {"id": name, "pass": False}

def run(case, root):
    if case == "bugfix":
        m = load(root / "pricing.py")
        return [check("normal", lambda: m.total_cents(125, 3) == 375),
                check("zero", lambda: m.total_cents(0, 5) == 0 and m.total_cents(90, 0) == 0),
                check("large", lambda: m.total_cents(123456789, 37) == 4567901193),
                check("existing_api", lambda: m.format_cents(123) == "1.23")]
    if case == "feature":
        m = load(root / "inventory.py")
        values = [" Foo ", "foo", "BAR", "", "  ", "bar", "Straße", "STRASSE"]
        original = values[:]
        return [check("dedupe_order", lambda: m.unique_tags(values) == ["Foo", "BAR", "Straße"]),
                check("no_mutation", lambda: values == original),
                check("empty", lambda: m.unique_tags([]) == []),
                check("existing_api", lambda: m.count_tags(["a", "a"]) == 2)]
    raise ValueError("Unknown code case")

if __name__ == "__main__":
    try:
        print(json.dumps(run(sys.argv[1], Path(sys.argv[2]))))
    except Exception:
        print(json.dumps([{"id": "candidate_execution", "pass": False}]))
