"""Versioned run artifacts and immutable experiment manifests."""
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def series_dir(runs, series):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", series):
        raise ValueError("series must be 1–80 letters, digits, dots, underscores or hyphens")
    path = Path(runs) / series
    if series == "legacy" or (path / "config.json").exists() or path.is_symlink():
        raise ValueError("reserved or existing legacy run name; choose a different --series")
    return path


@contextlib.contextmanager
def lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f"another process is using {directory}") from error
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def freeze_manifest(directory, settings, planned_runs):
    with lock(directory):
        path = directory / "manifest.json"
        manifest = {"schema_version": 1, "settings": settings, "planned_runs": planned_runs}
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            if any(saved[key] != manifest[key] for key in manifest):
                raise ValueError("series configuration changed; choose a new --series")
            return saved
        manifest["created_at"] = now()
        write_json(path, manifest)
        return manifest


def attempts(cell):
    return sorted(path for path in cell.glob("attempt-*") if path.is_dir())


def status(path):
    file = path / "status.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"status": "interrupted"}


def prepare_attempt(cell, fingerprint, max_attempts=2):
    previous = attempts(cell)
    for path in previous:
        config_path = path / "config.json"
        if config_path.exists():
            config = json.loads(config_path.read_text(encoding="utf-8"))
            if config.get("fingerprint") != fingerprint:
                raise ValueError("run configuration changed; choose a new --series")
        state = status(path)["status"]
        if state == "evaluating" and (path / "eval.json").exists():
            result = json.loads((path / "eval.json").read_text())
            state = ("infrastructure_error" if result.get("execution_status") == "infrastructure_error"
                     else "evaluated")
            write_json(path / "status.json", {"status": state, "at": now()})
        if state == "evaluated" or state == "evaluation_error":
            return path, True
        if state == "evaluating" or (state == "running" and (path / "patch.diff").exists()):
            # A completed agent with a saved patch must be recovered offline, never paid again.
            write_json(path / "status.json", {"status": "evaluation_error", "stage": "evaluating", "at": now()})
            return path, True
        if state in {"running", "interrupted"} and (path / "workspace.json").exists():
            write_json(path / "status.json", {"status": "interrupted", "at": now()})
            return path, True
        if state == "interrupted" and (path / "patch.diff").exists():
            return path, True
        if state == "running":
            write_json(path / "status.json", {"status": "interrupted", "at": now(),
                                               "reason": "previous process ended before finalizing"})
    if len(previous) >= max_attempts:
        return previous[-1], True
    path = cell / f"attempt-{len(previous) + 1:03d}"
    path.mkdir()
    return path, False


def source_hash(base):
    result = hashlib.sha256()
    for directory, dirs, names in os.walk(base, followlinks=False):
        dirs.sort()
        names.sort()
        for name in list(dirs) + names:
            path = Path(directory) / name
            if name in {"__pycache__", ".pytest_cache", ".DS_Store"}:
                if name in dirs:
                    dirs.remove(name)
                continue
            result.update(str(path.relative_to(base)).encode() + b"\0")
            if path.is_symlink():
                result.update(b"link\0" + os.readlink(path).encode() + b"\0")
            elif path.is_file():
                result.update(b"file\0" + str(path.stat().st_mode & 0o777).encode() + b"\0")
                with path.open("rb") as stream:
                    for part in iter(lambda: stream.read(1024 * 1024), b""):
                        result.update(part)
                result.update(b"\0")
            else:
                result.update(b"dir\0")
    return result.hexdigest()


def provenance(root, task_dir, source_hash, tree_hash):
    names = ("evaluate.py", "validate.py", "archcheck.py", "extract.py", "source.py",
             "aact_runner.ts", "rules/bcIsolation.ts", "native.py", "fixtures.py",
             "go_probe.py", "gradle_probe.py", "junit_report.py", "maven_probe.py",
             "dotnet_probe.py", "gradle_test_execution.gradle")
    checker_files = [root / "bench" / name for name in names]
    return {
        "task_hash": tree_hash(task_dir),
        "source_hash": source_hash,
        "checker_hash": digest({str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in checker_files}),
        "dependencies": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                         for name in ("requirements.lock", "package-lock.json")},
    }


def evaluation_environment(python):
    script = ("import importlib.metadata as m,json,sys; "
              "print(json.dumps({'python':sys.version,'packages':sorted("
              "(d.metadata['Name'],d.version) for d in m.distributions())}))")
    result = json.loads(subprocess.check_output([str(python), "-c", script], text=True, timeout=30))
    for binary, flag in (("node", "--version"), ("go", "version"), ("rustc", "--version")):
        path = shutil.which(binary)
        result[binary] = subprocess.check_output([path, flag], text=True, timeout=30).strip() if path else None
    return result


def save_evaluation(run_dir, result, version):
    record = {**result, "evaluation": {"created_at": now(), **version}}
    directory = run_dir / "evaluations"
    directory.mkdir(exist_ok=True)
    path = directory / f"{uuid.uuid4().hex}.json"
    write_json(path, record)
    return record
