"""Validate the core's required files and project registry (stdlib only)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "README.md", "AGENTS.md", "PROJECT_STATE.md", "projects.json",
    "docs/CONTINUITY.md", "docs/ENGINEERING.md",
    "templates/AGENTS.md", "templates/PROJECT_STATE.md",
    "skills/handoff/SKILL.md",
)

def validate():
    errors = [f"Missing or empty: {p}" for p in REQUIRED
              if not (ROOT / p).is_file() or not (ROOT / p).stat().st_size]
    if errors:
        return errors
    try:
        data = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"Registry unreadable: {e}"]
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("projects"), list):
        return ["Invalid registry schema"]
    ids, repos = set(), set()
    for entry in data["projects"]:
        if not isinstance(entry, dict):
            errors.append("Invalid project entry")
            continue
        pid, repo = entry.get("id"), entry.get("repository")
        if not isinstance(pid, str) or not re.fullmatch(r"[a-z0-9-]+", pid) or pid in ids:
            errors.append(f"Invalid or duplicate project id: {pid}")
        else:
            ids.add(pid)
        identity = entry.get("identity")
        if identity == "verified":
            if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
                errors.append(f"{pid}: verified repository must be owner/name")
            elif repo.lower() in repos:
                errors.append(f"{pid}: duplicate verified repository")
            else:
                repos.add(repo.lower())
            if not isinstance(entry.get("branch"), str) or not entry["branch"]:
                errors.append(f"{pid}: missing branch")
            if entry.get("visibility") not in {"public", "private", "internal"}:
                errors.append(f"{pid}: missing verified visibility")
        elif identity == "pending":
            if repo is not None or entry.get("integration") != "pending":
                errors.append(f"{pid}: pending identity cannot be integrated")
        else:
            errors.append(f"{pid}: invalid identity")
        if entry.get("integration") not in {"pending", "integrated"}:
            errors.append(f"{pid}: invalid integration status")
    return errors

if __name__ == "__main__":
    failures = validate()
    if failures:
        print("\n".join(failures))
        raise SystemExit(1)
    print("Core validation passed")
