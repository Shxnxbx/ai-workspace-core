"""Probe an explicitly trusted independent Windows CLI from a standalone terminal."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
COMMAND = "Get-Content -LiteralPath ./AGENTS.md -TotalCount 1"
PROMPT = f"Read only the first line of AGENTS.md once using {COMMAND}. Return it. No other tools or delegation."


def verify(events, expected):
    commands = [e["item"] for e in events if e["type"] == "item.completed"
                and e["item"]["type"] == "command_execution"]
    if not events or events[-1]["type"] != "turn.completed" or len(commands) != 1:
        raise ValueError("Missing completion or unexpected command count")
    result = commands[0]
    shell = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    # Some Windows JSONL renderers double the path separators inside the command.
    accepted = {COMMAND}
    for path in (str(shell), str(shell).replace("\\", "\\\\")):
        accepted.update({f'"{path}" -Command \'{COMMAND}\'', f'"{path}" -Command "{COMMAND}"'})
    if (result["exit_code"] != 0 or result["status"] != "completed"
            or result["command"].casefold() not in {cmd.casefold() for cmd in accepted}
            or result["aggregated_output"].strip() != expected):
        raise ValueError("CLI read not verified")


def check(cli, run):
    if os.name != "nt" or not cli.is_absolute() or cli.name.lower() != "codex.exe" or not cli.is_file():
        raise ValueError("Expected absolute trusted Windows codex.exe path")
    if os.getenv("CODEX_APP_RUNTIME_CLI_PATH") or os.getenv("CODEX_THREAD_ID"):
        raise ValueError("Use an independent terminal outside the desktop runtime")
    opts = dict(cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, check=True, encoding="utf8")
    version = subprocess.run([cli, "--version"], timeout=15, **opts).stdout.strip()
    if version != "codex-cli 0.180.0":
        raise ValueError("Unverified CLI version")
    if not run:
        return version
    expected = (ROOT / "AGENTS.md").read_text(encoding="utf8").splitlines()[0]
    result = subprocess.run([cli, "-a", "never", "exec", "--sandbox", "read-only", "--ephemeral",
                             "--no-subagents", "--no-read-memories", "--json", PROMPT], timeout=180, **opts)
    verify([json.loads(line) for line in result.stdout.splitlines()], expected)
    return expected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--run", action="store_true", help="Run one authorized model task")
    args = parser.parse_args()
    try:
        print(check(args.cli, args.run))
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"CLI check failed ({type(exc).__name__}). Check terminal, version and read evidence.\n")
