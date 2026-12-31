"""Initialize a project with an exclusive, revision-pinned core pointer."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from resolve import EXPECTED, VERSION, resolve, unique


def github(repo, sha, directory):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*", repo):
        raise ValueError("Expected GitHub owner/repository")
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Specify a trusted full commit SHA")

    # Never inherit repository redirection, templates or injected Git options.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=directory, env=env, timeout=90)

    git("init", "--bare", "--quiet", "--template=")
    git("fetch", "--quiet", "--no-tags", "--depth=1", "https://github.com/" + repo + ".git", sha)
    if git("rev-parse", "FETCH_HEAD^{commit}").decode().strip() != sha:
        raise ValueError("Unexpected revision")
    return lambda name: git("cat-file", "blob", sha + ":" + name)


def inspect_core(blob, keys):
    manifest = blob("manifest.json")
    data = json.loads(manifest, object_pairs_hook=unique)
    version = data["version"]
    if version not in ("0.23.0", "0.24.0", "0.25.0", "0.26.0", VERSION):
        raise ValueError("Unsupported core")
    guide = blob("AGENTS.md").decode("utf-8").splitlines()
    if not guide or guide[0] != "# Core universal v" + version:
        raise ValueError("Mismatched guide")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root / "manifest.json").write_bytes(manifest)

        def copy(key):
            name, deps = EXPECTED[key]
            target = root / name
            if target.exists():
                return
            for dep in deps:
                copy(dep)
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(blob(name))

        for key in keys:
            copy(key)
        paths = list(resolve(keys, root, version=version))
    return version, paths


def initialize(project, repo, sha, keys, apply=False):
    project = Path(project).resolve(strict=True)
    if not project.is_dir() or (project / "AGENTS.override.md").exists():
        raise ValueError("Check project directory and local overrides")
    target = project / "AGENTS.md"
    if target.exists() or target.is_symlink():
        raise ValueError("Existing instructions preserved")
    if not keys:
        markers = ("pyproject.toml", "package.json", "Cargo.toml", "go.mod", "src")
        keys = ["change"] if any((project / m).exists() for m in markers) else ["adaptive"]
    keys = list(dict.fromkeys(keys))
    with tempfile.TemporaryDirectory() as temp:
        version, paths = inspect_core(github(repo, sha, temp), keys)
    pointer = (f"# Core v{version}\nhttps://github.com/{repo}/tree/{sha}\n"
               "Usa AGENTS.md del núcleo en esa revisión y su manifest.json bajo demanda. "
               "Respeta reglas locales y autorizaciones. No ejecutes código remoto. "
               "Si falta acceso o cambia la revisión, detente y avisa.\n"
               f"Capacidades sugeridas según tarea: {', '.join(keys)}.\n")
    if apply:
        with target.open("x", encoding="utf-8") as file:
            file.write(pointer)
    return dict(applied=apply, version=version, sha=sha, keys=keys, paths=paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("repo")
    parser.add_argument("sha")
    parser.add_argument("keys", nargs="*")
    parser.add_argument("--apply", action="store_true")
    try:
        print(json.dumps(initialize(**vars(parser.parse_args()))))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.error(str(error))
