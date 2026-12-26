"""Validate the universal core's required files (stdlib only)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "scripts/activation.py", "docs/ACTIVATION.md", "tests/test_activation.py",
    "scripts/team_trial.py", "docs/TEAM_TRIAL.md",
    "scripts/team.py", "docs/TEAM.md",
    "scripts/bootstrap.py", "docs/BOOTSTRAP.md",
    "manifest.json", "docs/POINTERS.md", "scripts/resolve.py",
    "docs/EVENTS.md", "scripts/event_cycle.mjs",
    "docs/PEER_CYCLE.md", "scripts/peer_cycle.mjs", "tests/peer_cycle.test.mjs",
    "docs/ADAPTIVE.md", "scripts/adaptive.py", "scripts/project_trial.py", "tests/test_adaptive.py",
    "docs/AUTONOMY.md", "scripts/autonomy.py", "scripts/continuation.py", "tests/test_autonomy.py",
    "docs/DIRECT.md", "scripts/direct_trial.py", "tests/test_direct_trial.py",
    "docs/FOCUS.md", "scripts/focus.py", "scripts/focus_trial.py", "tests/test_focus.py",
    "docs/OUTPUT.md", "scripts/row_output.py", "scripts/output_trial.py", "tests/test_output.py",
    "docs/UNCACHED.md", "scripts/read_batch.py", "scripts/batch_trial.py", "tests/test_batch.py",
    "docs/EFFICIENCY.md", "scripts/source_packet.py", "scripts/packet_trial.py",
    "scripts/quality_usage.py", "tests/test_efficiency.py",
    "docs/BACKGROUND.md", "scripts/chat_relay.py", "scripts/chat_dispatch.mjs",
    "scripts/chat_local.mjs", "tests/test_chat_relay.py", "tests/chat_dispatch.test.mjs",
    "docs/MULTICHAT.md", "skills/chat-coordination/SKILL.md",
    "scripts/chat_tasks.py", "tests/test_chat_tasks.py",
    "agents/researcher.toml", "agents/implementer.toml", "agents/critical_reviewer.toml",
    "scripts/tree_usage.py", "scripts/cli_check.py", "docs/RELEASE_011.md", "tests/test_release011.py",
    "README.md", "AGENTS.md", "PROJECT_STATE.md",
    "docs/CONTINUITY.md", "docs/ENGINEERING.md",
    "templates/AGENTS.md", "templates/PROJECT_STATE.md",
    "skills/handoff/SKILL.md", "playbooks/change.md", "playbooks/review.md",
    "playbooks/research.md", "scripts/install_global.py", "tests/test_core.py",
    "docs/MIGRATION.md", "scripts/context_budget.py", "tests/test_context_budget.py",
    "scripts/token_usage.py", "tests/test_token_usage.py",
    "evals/cases.json", "evals/check_code.py", "scripts/evaluate.py",
    "tests/test_evaluate.py", "docs/EVALUATION.md",
    "docs/TOOL_SELECTION.md", "scripts/select_tools.py", "tests/test_tool_selection.py",
    "docs/FAILURE_RECOVERY.md", "docs/AGENTS_ARCHITECTURE.md",
    "scripts/failure_recovery.py", "tests/test_failure_recovery.py",
    "skills/verifier/SKILL.md", "agents/verifier.toml", "docs/VERIFIER.md",
    "scripts/install_agent.py", "tests/test_verifier.py",
    "docs/ORCHESTRATION.md", "docs/DESKTOP_SETUP.md",
    "docs/SELF_IMPROVEMENT.md", "scripts/review_improvement.py", "tests/test_self_improvement.py",
)

def validate():
    errors = [f"Missing or empty: {p}" for p in REQUIRED
              if not (ROOT / p).is_file() or not (ROOT / p).stat().st_size]
    if (ROOT / "projects.json").exists():
        errors.append("The core must not contain a centralized project registry.")
    if (ROOT / "AGENTS.md").is_file() and (ROOT / "AGENTS.md").stat().st_size > 2048:
        errors.append("Global guidance exceeds the 2 KiB budget.")
    guide = ROOT / "AGENTS.md"
    if guide.is_file():
        first_rule = next((line for line in guide.read_text(encoding="utf-8").splitlines() if line.startswith("- ")), "")
        if not first_rule.startswith("- Prioridad absoluta: calidad antes que tokens."):
            errors.append("Quality-first principle must remain the first global rule.")
    import json
    from resolve import EXPECTED, resolve
    routes = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))["routes"]
    modules = {p.relative_to(ROOT).as_posix() for folder, ext in
               (("docs", "*.md"), ("playbooks", "*.md"), ("agents", "*.toml"))
               for p in (ROOT / folder).rglob(ext)}
    if modules != {path for path, _ in EXPECTED.values()}:
        errors.append("Unindexed or missing module")
    if set(routes) != set(EXPECTED):
        errors.append("Unexpected or missing capability")
    try:
        resolve(list(routes))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError) as error:
        errors.append(str(error))
    return errors

if __name__ == "__main__":
    failures = validate()
    if failures:
        print("\n".join(failures))
        raise SystemExit(1)
    print("Universal core validation passed")
