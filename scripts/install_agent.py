"""Install one explicitly selected profile; preserve other/local custom profiles."""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("verifier", "researcher", "implementer", "critical_reviewer")

def install(home, mode, profile="verifier"):
    if profile not in PROFILES or mode not in ("check", "preview", "apply"):
        raise ValueError("Invalid profile or mode")
    target = home / "agents" / f"{profile}.toml"
    content = (ROOT / "agents" / target.name).read_bytes()
    if target.is_symlink() or target.parent.is_symlink():
        raise ValueError("Refusing symlink target")
    old = target.read_bytes() if target.exists() else None
    if mode == "check":
        if old != content:
            raise ValueError("Agent profile absent or differs")
        return "Verified"
    if old == content:
        return "Already up to date"
    if old is not None:
        raise ValueError("Existing agent profile differs; preserve it and review manually")
    if mode == "preview":
        return f"Would install to {target}"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(content)
    return f"Installed to {target}"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"))
    parser.add_argument("--profile", choices=PROFILES, default="verifier")
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--apply", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        print(install(args.home.expanduser(), "apply" if args.apply else "check" if args.check else "preview", args.profile))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
