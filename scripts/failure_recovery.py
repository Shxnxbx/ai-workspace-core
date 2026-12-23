"""Recommend a bounded recovery step. Never execute, sleep, or retry automatically."""
import argparse
import json
from pathlib import Path

FAILURES = {"transient", "timeout", "rate_limit", "quota", "authentication",
            "permission_denied", "security_denied", "invalid_request", "not_found",
            "contradiction", "unknown"}
FLAGS = ("verification_available", "alternative_available", "alternative_authorized",
         "alternative_equivalent", "correction_verified", "write_rejected_confirmed")

def plan(event):
    if not isinstance(event, dict):
        raise ValueError("Expected event object")
    operation, failure = event.get("operation"), event.get("failure")
    if operation not in {"read", "write"} or failure not in FAILURES:
        raise ValueError("Invalid operation or failure classification")
    for flag in FLAGS:
        if flag in event and type(event[flag]) is not bool:
            raise ValueError(f"Invalid {flag}")
    counts = {}
    for key in ("attempts", "same_strategy_attempts", "remaining_attempts"):
        value = event.get(key)
        if type(value) is not int or value < 0:
            raise ValueError(f"Invalid {key}")
        counts[key] = value
    if counts["same_strategy_attempts"] > counts["attempts"] or counts["attempts"] < 1:
        raise ValueError("Invalid attempt history")
    wait = event.get("retry_after_seconds")
    if wait is not None and (type(wait) is not int or wait < 0):
        raise ValueError("Invalid retry_after_seconds")
    def result(action, reason, **extra):
        return {"action": action, "reason": reason, "execute": False, **extra}

    if failure in {"permission_denied", "security_denied"}:
        return result("stop", "Respect explicit denial; do not bypass or switch routes")
    if failure == "authentication":
        return result("request_authorized_access", "Authentication is required; do not guess credentials")
    if failure == "quota":
        return result("stop", "Quota exhausted; do not incur cost or evade limit")
    if counts["remaining_attempts"] == 0:
        return result("report_blocker", "Declared attempt budget exhausted")
    if failure == "rate_limit":
        return result("defer" if wait is not None else "report_blocker",
                      "Respect provider rate limit; verify uncertain write outcome before any later retry",
                      retry_after_seconds=wait)
    if operation == "write":
        if not event.get("write_rejected_confirmed", False):
            return result("verify_outcome" if event.get("verification_available") else "report_blocker",
                          "Write outcome is unknown; never duplicate an unverified write")
        return result("review_before_retry", "Write rejected; verify corrected action and authority before any new attempt")
    if counts["attempts"] >= 3:
        return result("report_blocker", "Total read attempt limit reached")
    if failure in {"transient", "timeout"} and counts["same_strategy_attempts"] < 2:
        return result("retry_read_once", "Transient read failure; one bounded retry if authorized")
    if failure == "invalid_request" and event.get("correction_verified") and counts["same_strategy_attempts"] < 2:
        return result("correct_read_once", "Verified correction changes the failed request")
    if failure in {"contradiction", "unknown"} and event.get("verification_available") and counts["same_strategy_attempts"] < 2:
        return result("verify_evidence", "Clarify evidence rather than repeating the same query")
    if all(event.get(k, False) for k in ("alternative_available", "alternative_authorized", "alternative_equivalent")):
        return result("change_strategy", "Equivalent authorized alternative; do not exceed total budget")
    return result("report_blocker", "No justified authorized recovery; report evidence and limits")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(plan(json.loads(args.event.read_text(encoding="utf-8-sig"))), indent=2))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
