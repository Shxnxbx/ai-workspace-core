"""Pure event-driven team selection. Native dispatch belongs to the controller."""
import json
import sys

if __package__:
    from .adaptive import decide
else:
    from adaptive import decide

ROLES = {"researcher", "critical_reviewer", "implementer", "verifier"}


def require(ok):
    if not ok:
        raise ValueError("Invalid team evidence")


def label(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def compose(*, task, revision, authorized, complete, checked, available, active,
            linked=False, independent=False, high_impact=False, changed=False,
            failed=False, repairs=0, question=False, conflict=False, parallel=False,
            pending_review=False, review=None, disjoint=False):
    """Use a fresh trusted snapshot for one project/task. Never infer consent."""
    require(label(task) and label(revision) and type(disjoint) is bool)
    require(not disjoint or (question and parallel))
    require(all(type(v) is bool for v in (checked, question, conflict, parallel,
                                          pending_review, independent, high_impact)))
    require(isinstance(available, list) and set(available) <= ROLES)
    require(isinstance(active, dict) and set(active) <= ROLES)
    require(all(label(v) for v in active.values()) and len(set(active.values())) == len(active))
    mandatory = independent or high_impact or conflict or pending_review
    verified = False
    if review is not None:
        require(isinstance(review, dict) and set(review) ==
                {"task", "revision", "authors", "reviewer", "evidence"})
        require(isinstance(review["authors"], list) and review["authors"] and
                all(label(a) for a in review["authors"]))
        require(label(review["reviewer"]) and label(review["evidence"]))
        require(review["reviewer"].casefold() not in {a.casefold() for a in review["authors"]})
        require(review["task"] == task and review["revision"] == revision)
        verified = True
    decision = decide(authorized=authorized, complete=complete, linked=linked,
                      independent=mandatory, high_impact=high_impact,
                      reviewer_available=verified or "verifier" in available,
                      changed=changed, failed=failed, repairs=repairs)
    pending = mandatory and not (verified and authorized and not active and checked and complete and not
                                  (changed or failed or conflict or question or parallel))

    def plan(action, roles=()):
        missing = sorted(set(roles) - set(available))
        if action == "delegate" and active.keys() - set(roles):
            action, roles = "reconcile", ()
        start = [] if missing else [r for r in roles if r not in active]
        return dict(task=task, revision=revision, action="blocked" if missing else action,
                    start=start, keep=[r for r in roles if r in active and r in available],
                    reconcile=[r for r in active if r not in roles or r not in available],
                    missing=missing, pending_review=pending)

    if decision.route in ("stop", "recheck"):
        return plan(decision.route)
    if active.keys() - set(available):
        return plan("blocked")
    if decision.route == "blocked":
        return plan("blocked", ["verifier"])
    if disjoint and complete and not (failed or conflict):
        return plan("delegate", ["researcher", "implementer"])
    if question:
        return plan("delegate", ["researcher"])
    if decision.route == "gather":
        return plan("gather")
    if conflict or decision.route == "diagnose":
        return plan("delegate", ["critical_reviewer"])
    if failed:
        return plan("repair")
    if parallel:
        return plan("delegate", ["implementer"])
    if active.keys() - {"verifier"}:
        return plan("reconcile")
    if not checked:
        return plan("focused" if linked else "direct")
    if pending:
        return plan("delegate", ["verifier"])
    return plan("reconcile" if active else "finish")


if __name__ == "__main__":
    print(json.dumps(compose(**json.load(sys.stdin)), ensure_ascii=True))
