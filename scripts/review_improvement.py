"""Check an improvement dossier for review readiness, never approve or write."""
import argparse
import json
from pathlib import Path
import re

REQUIRED_CHECKS = {"original_problem", "quality", "regressions"}

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}", value) is not None

def assess(record, base, candidate):
    if not valid_sha(base) or not valid_sha(candidate) or base == candidate:
        raise ValueError("Expected distinct current base and candidate Git SHAs")
    if not isinstance(record, dict):
        raise ValueError("Expected a dossier object")
    issues = []
    for field in ("problem", "evidence", "change", "rollback", "author"):
        if not nonempty(record.get(field)):
            issues.append(f"Missing {field}")
    if record.get("base") != base or record.get("candidate") != candidate:
        issues.append("Stale or mismatched dossier revision")
    checks = record.get("checks")
    if not isinstance(checks, dict):
        checks = {}
    for key in sorted(REQUIRED_CHECKS | checks.keys()):
        check = checks.get(key)
        if not isinstance(check, dict) or check.get("status") != "pass" or not nonempty(check.get("evidence")):
            issues.append(f"Missing passing evidence: {key}")
    review = record.get("review")
    if not isinstance(review, dict):
        review = {}
    reviewer = review.get("reviewer")
    author = record.get("author")
    if not nonempty(reviewer) or not nonempty(author) or reviewer.strip().casefold() == author.strip().casefold():
        issues.append("Independent reviewer not identified")
    if review.get("candidate") != candidate:
        issues.append("Review does not match candidate")
    if review.get("verdict") != "pass" or not nonempty(review.get("evidence")):
        issues.append("Independent review not passing or lacks evidence")
    reverse = record.get("disputed", False)
    if type(reverse) is not bool or reverse:
        issues.append("Unresolved material dispute")
    return {"readiness": "blocked" if issues else "ready_for_human_review",
            "issues": issues, "authorized": False, "execute": False,
            "note": "Structure only; verify evidence and obtain applicable explicit authorization."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dossier", type=Path)
    parser.add_argument("--base", required=True)
    parser.add_argument("--candidate", required=True)
    args = parser.parse_args()
    try:
        result = assess(json.loads(args.dossier.read_text(encoding="utf-8-sig")), args.base, args.candidate)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    raise SystemExit(1 if result["issues"] else 0)

if __name__ == "__main__":
    main()
