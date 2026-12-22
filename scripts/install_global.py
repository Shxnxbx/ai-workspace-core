"""Opt-in installer for local Codex global guidance. No dependencies or network."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MARK = b"<!-- ai-workspace-core managed sha256:"

def render():
    rules = (ROOT / "AGENTS.md").read_bytes()
    if len(rules) > 2048:
        raise ValueError("Core guidance exceeds 2 KiB")
    location = str(ROOT)
    if "\n" in location or "\r" in location:
        raise ValueError("Invalid core path")
    body = ("Core directory (resolve module paths here): " + location + "\n\n").encode() + rules
    return MARK + hashlib.sha256(body).hexdigest().encode() + b" -->\n" + body

def managed(data):
    header, separator, body = data.partition(b"\n")
    return bool(separator and header == MARK + hashlib.sha256(body).hexdigest().encode() + b" -->")

def install(home, mode):
    target = home / "AGENTS.md"
    override = home / "AGENTS.override.md"
    if override.exists() and override.read_bytes().strip():
        raise ValueError("Active AGENTS.override.md; resolve it manually first")
    if target.is_symlink():
        raise ValueError("Refusing to overwrite symlink")
    old = target.read_bytes() if target.exists() else None
    expected = render()
    if mode == "check":
        if old != expected:
            raise ValueError("Global instructions not installed or out of date")
        return "Verified"
    if old == expected:
        return "Already up to date"
    if old is not None and old.strip() and not managed(old):
        raise ValueError("Existing global rules are unmanaged or edited; preserve and reconcile manually")
    if mode == "preview":
        return f"Would write {len(expected)} bytes to {target}"
    home.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".core-", dir=home)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(expected)
        # Recheck if the file changed during preparation.
        if target.is_symlink() or (target.read_bytes() if target.exists() else None) != old:
            raise ValueError("Global rules changed; refusing to overwrite")
        os.replace(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return f"Installed {len(expected)} bytes to {target}"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        print(install(args.home.expanduser(), "apply" if args.apply else "check" if args.check else "preview"))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
