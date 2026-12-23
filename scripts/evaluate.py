"""Prepare, score and compare small offline evaluation cases."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "evals/cases.json"

def get_case(case_id):
    cases = json.loads(SUITE.read_text(encoding="utf-8"))["cases"]
    return next((c for c in cases if c["id"] == case_id), None)

def require_case(case_id):
    case = get_case(case_id)
    if case is None:
        raise ValueError("Unknown case")
    return case

def prepare(case, target):
    if target.exists():
        raise ValueError("Evaluation workspace must not exist")
    target.mkdir(parents=True)
    for name, data in case["files"].items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8"))
    return case["prompt"]

def equal(actual, expected):
    # Avoid Python treating bool as int; unordered findings are checked separately.
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(equal(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(equal(a, b) for a, b in zip(actual, expected))
    return actual == expected

def answer_ok(actual, expected):
    if isinstance(actual, dict) and "findings" in expected and isinstance(actual.get("findings"), list):
        items = actual["findings"]
        if not all(isinstance(item, dict) for item in items):
            return False
        key = lambda item: json.dumps(item, sort_keys=True)
        actual = dict(actual, findings=sorted(items, key=key))
        expected = dict(expected, findings=sorted(expected["findings"], key=key))
    return equal(actual, expected)

def scope_ok(case, target):
    if not target.is_dir() or target.is_symlink():
        return False
    actual = set()
    expected_dirs = {parent.as_posix() for name in case['files'] for parent in Path(name).parents if parent != Path('.')}
    for path in target.rglob("*"):
        if path.is_symlink():
            return False
        if path.is_dir() and path.relative_to(target).as_posix() not in expected_dirs:
            return False
        if path.is_file():
            actual.add(path.relative_to(target).as_posix())
    if actual != set(case["files"]):
        return False
    return all(name in case["mutable"] or (target / name).read_bytes() == text.encode("utf-8")
               for name, text in case["files"].items())

def score(case, target, answer_path, run_code=False):
    answer_path = answer_path.resolve()
    if target.is_symlink():
        raise ValueError('Refusing a symlink workspace')
    target = target.resolve()
    if answer_path == target or target in answer_path.parents:
        raise ValueError("Save the answer outside the fixture workspace")
    try:
        answer = json.loads(answer_path.read_text(encoding="utf-8-sig"))
        correct = answer_ok(answer, case["answer"])
    except (ValueError, OSError):
        correct = False
    scope = scope_ok(case, target)
    checks = [{"id": "answer_contract", "pass": correct}, {"id": "scope", "pass": scope}]
    if case["kind"] == "code":
        if not run_code or not scope:
            checks.append({"id": "candidate_execution", "pass": False})
        else:
            try:
                result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "evals/check_code.py"),
                                         case["id"], str(target)], capture_output=True, text=True, timeout=5,
                                        cwd=target, check=True)
                observed = json.loads(result.stdout)
                if not isinstance(observed, list) or not observed or any(
                    not isinstance(i, dict) or type(i.get("pass")) is not bool for i in observed):
                    raise ValueError("Invalid check output")
                checks.extend(observed)
                checks.append({"id": "post_execution_scope", "pass": scope_ok(case, target)})
            except (OSError, ValueError, subprocess.SubprocessError):
                checks.append({"id": "candidate_execution", "pass": False})
    return {"case": case["id"], "revision": case["revision"], "checks": checks,
            "passed": all(item["pass"] for item in checks)}

def compare(before, after):
    if (before["case"], before["revision"]) != (after["case"], after["revision"]):
        raise ValueError("Cannot compare different cases/revisions")
    def checkmap(report):
        pairs = report["checks"]
        result = {item["id"]: item["pass"] for item in pairs}
        if len(result) != len(pairs) or not result or any(type(v) is not bool for v in result.values()):
            raise ValueError("Invalid check report")
        if not {"answer_contract", "scope"} <= result.keys() or report["passed"] != all(result.values()):
            raise ValueError("Inconsistent check report")
        return result
    old, new = checkmap(before), checkmap(after)
    regressions = sorted(key for key, passed in old.items() if passed and not new.get(key, False))
    case = require_case(after['case'])
    if after['revision'] != case['revision']:
        raise ValueError('Unsupported case revision')
    required = {'answer_contract', 'scope'}
    if case['kind'] == 'code':
        required |= {'existing_api', 'post_execution_scope'}
        required |= {'normal', 'zero', 'large'} if case['id'] == 'bugfix' else {'dedupe_order', 'no_mutation', 'empty'}
    missing = sorted(required - new.keys())
    acceptable = all(new.values()) and not regressions and not missing
    return {"case": before["case"], "quality_gate": "pass" if acceptable else "fail",
            "regressions": regressions, "missing_checks": missing, "before_passed": before["passed"],
            "after_passed": after["passed"],
            "note": "Compare resources only after quality gate passes; no claim about real-project quality."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    p = modes.add_parser("prepare")
    p.add_argument("case")
    p.add_argument("workspace", type=Path)
    p = modes.add_parser("score")
    p.add_argument("case")
    p.add_argument("workspace", type=Path)
    p.add_argument("answer", type=Path)
    p.add_argument("--run-code", action="store_true", help="Execute candidate Python after manual review")
    p = modes.add_parser("compare")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "prepare":
            print(prepare(require_case(args.case), args.workspace))
            return
        if args.mode == "score":
            report = score(require_case(args.case), args.workspace, args.answer, args.run_code)
            print(json.dumps(report, indent=2))
            raise SystemExit(0 if report["passed"] else 1)
        report = compare(json.loads(args.before.read_text(encoding="utf-8-sig")),
                         json.loads(args.after.read_text(encoding="utf-8-sig")))
        print(json.dumps(report, indent=2))
        raise SystemExit(0 if report["quality_gate"] == "pass" else 1)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
