"""Materialize pinned upstream task sources outside the benchmark fixtures."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".sources"
COPY_IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")


def task_python(task):
    env_dir = task.get("python_env")
    if env_dir is None:
        return Path(sys.executable)
    python = ROOT / env_dir / "bin" / "python"
    if not python.is_file():
        raise FileNotFoundError(f"{task['id']}: missing {python}. See the setup in the case's arch/rule.md.")
    return python


def populated_submodules(checkout):
    config = checkout / ".gitmodules"
    if not config.is_file():
        return False
    entries = subprocess.run(["git", "config", "--file", str(config), "--get-regexp", r"^submodule\..*\.path$"],
                             capture_output=True, text=True, timeout=10)
    if entries.returncode not in {0, 1}:
        raise RuntimeError(f"invalid submodule configuration: {entries.stderr.strip()}")
    paths = (checkout / line.split(maxsplit=1)[1] for line in entries.stdout.splitlines())
    return any(path.is_dir() and any(path.iterdir()) for path in paths)


def task_source(task_dir, task):
    source = task.get("source")
    if source is None:
        return task_dir / "repo"

    url, commit = source["url"], source["commit"]
    remote = urlsplit(url)
    if remote.scheme != "https" or not remote.hostname or remote.username is not None:
        raise ValueError(f"{task_dir.name}: source.url must be a public HTTPS Git URL")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError(f"{task_dir.name}: source.commit must be a full Git SHA")

    submodules = sorted({Path(path).as_posix() for path in source.get("submodules", [])})
    for path in submodules:
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError(f"{task_dir.name}: invalid submodule path {path!r}")

    selection = hashlib.sha256(json.dumps(submodules).encode()).hexdigest()
    cached = CACHE / f"{commit}-{selection}"
    if cached.is_dir():
        return cached

    legacy = CACHE / commit
    if not submodules and legacy.is_dir() and not populated_submodules(legacy):
        return legacy

    CACHE.mkdir(exist_ok=True)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    git = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false"]
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        checkout = Path(tmp) / "checkout"
        subprocess.run([*git, "init", "-q", str(checkout)], check=True, env=env)
        fetched = subprocess.run(
            [*git, "fetch", "-q", "--depth=1", "--no-tags", "--", url, commit],
            cwd=checkout, capture_output=True, text=True, env=env, timeout=180,
        )
        if fetched.returncode:
            raise RuntimeError(f"{task_dir.name}: could not fetch {commit} from {url}: {fetched.stderr.strip()}")
        actual = subprocess.check_output(
            [*git, "rev-parse", "FETCH_HEAD"], cwd=checkout, text=True, env=env,
        ).strip()
        if actual != commit:
            raise RuntimeError(f"{task_dir.name}: expected {commit}, fetched {actual}")
        subprocess.run(
            [*git, "checkout", "-q", "--detach", commit], cwd=checkout, check=True, env=env,
        )
        if submodules:
            subprocess.run(
                [*git, "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
                 "submodule", "update", "--init", "--depth=1", "--", *submodules],
                cwd=checkout, check=True, env=env, timeout=180,
            )
            for path in submodules:
                (checkout / path / ".git").unlink()
        shutil.rmtree(checkout / ".git")
        try:
            checkout.rename(cached)
        except OSError:
            if not cached.is_dir():
                raise
    return cached
