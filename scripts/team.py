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
            pending_review=False, review=None, disjoint=False, rejected_revision=None,
            rejected_revisions=()):
    """Use a fresh trusted snapshot for one project/task. Never infer consent."""
    require(label(task) and label(revision) and type(disjoint) is bool)
    require(not disjoint or (question and parallel))
    require(all(type(v) is bool for v in (checked, question, conflict, parallel,
                                          pending_review, independent, high_impact)))
    require(isinstance(available, list) and set(available) <= ROLES)
    require(isinstance(active, dict) and set(active) <= ROLES)
    require(all(label(v) for v in active.values()) and len(set(active.values())) == len(active))
    require(rejected_revision is None or label(rejected_revision))
    require(isinstance(rejected_revisions, (tuple, list)) and all(label(r) for r in rejected_revisions))
    history = set(rejected_revisions)
    if rejected_revision is not None:
        history.add(rejected_revision)
    if revision in history:
        rejected_revision = revision
    mandatory = independent or high_impact or conflict or pending_review or rejected_revision is not None
    verified = False
    if review is not None:
        require(isinstance(review, dict) and set(review) - {"verdict"} ==
                {"task", "revision", "authors", "reviewer", "evidence"})
        require(isinstance(review["authors"], list) and review["authors"] and
                all(label(a) for a in review["authors"]))
        require(label(review["reviewer"]) and label(review["evidence"]))
        require(review["reviewer"].casefold() not in {a.casefold() for a in review["authors"]})
        require(review["task"] == task and review["revision"] == revision)
        verified = review.get("verdict") == "pass"
        if review.get("verdict") == "reject":
            rejected_revision = revision
            history.add(revision)
        mandatory = True
    unresolved = rejected_revision == revision
    verified = verified and not unresolved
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
                    missing=missing, pending_review=pending,
                    rejected_revision=rejected_revision if pending else None,
                    rejected_revisions=sorted(history))

    if decision.route in ("stop", "recheck"):
        return plan(decision.route)
    if active.keys() - set(available):
        return plan("blocked")
    if decision.route == "blocked":
        return plan("blocked", ["verifier"])
    if decision.route == "gather":
        return plan("gather")
    if conflict or decision.route == "diagnose":
        return plan("delegate", ["critical_reviewer"])
    if unresolved or (review is not None and not verified):
        if active:
            return plan("reconcile")
        if unresolved and not repairs:
            return plan("repair")
        return plan("blocked")
    if failed:
        return plan("repair")
    if disjoint:
        return plan("delegate", ["researcher", "implementer"])
    if question:
        return plan("delegate", ["researcher"])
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
    if __package__:
        from .quality_usage import exact_json
    else:
        from quality_usage import exact_json
    print(json.dumps(compose(**exact_json(sys.stdin.read())), ensure_ascii=True))
