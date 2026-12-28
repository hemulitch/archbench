"""Fetch pinned source snapshots and the caches required by offline task probes."""
import argparse
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import yaml

from source import ROOT, COPY_IGNORE, task_python, task_source


def run(command, cwd=ROOT, **settings):
    print(f"  {' '.join(map(str, command))}", flush=True)
    subprocess.run(list(map(str, command)), cwd=cwd,
                   env={**os.environ, **settings}, check=True)


def fetch_source(task_dir, task):
    for attempt in range(3):
        try:
            return task_source(task_dir, task)
        except (RuntimeError, subprocess.SubprocessError):
            if attempt == 2:
                raise
            print(f"  source fetch failed, retry {attempt + 2}/3", flush=True)
            time.sleep(2)


def prepare_task(task_dir, task):
    base = fetch_source(task_dir, task)
    number = int(task["id"].split("_", 1)[0][1:])
    if number == 24:
        python = task_python(task)
        with tempfile.TemporaryDirectory() as temp:
            build = Path(temp)
            run([python, "setup.py", "build_ext", "--inplace", "--parallel", "4",
                 "--build-lib", build / "lib", "--build-temp", build / "obj"],
                cwd=base, SETUPTOOLS_SCM_PRETEND_VERSION="5.2.dev0")
        return
    if number not in {10, 17, 18, 27, 29, 31}:
        return
    # Keep module downloads and Cargo.lock changes out of the pinned source cache.
    with tempfile.TemporaryDirectory() as temp:
        workspace = Path(temp) / "workspace"
        shutil.copytree(base, workspace, symlinks=True, ignore=COPY_IGNORE)
        if number == 31:
            shutil.copyfile(task_dir / "test/Cargo.lock", workspace / "Cargo.lock")
            run(["cargo", "fetch", "--locked"], cwd=workspace)
            run(["cargo", "test", "--offline", "--locked", "-p", "tokio@1.20.1", "--features", "sync",
                 "--test", "sync_broadcast", "--no-run"], cwd=workspace,
                CARGO_TARGET_DIR=str(task_dir / "test/target"))
            return
        go = os.environ.get("ARCHBENCH_CADDY_GO", "go") if number == 29 else "go"
        env = {"GOWORK": "off", "GOTOOLCHAIN": "go1.23.6" if number == 27 else "local"}
        run([go, "mod", "download"], cwd=workspace, **env)
        if number == 10:
            run([go, "mod", "download", "github.com/lestrrat-go/sfv@v1.0.0",
                 "github.com/lestrrat-go/blackmagic@v1.0.4"], cwd=workspace, **env)
        elif number == 17:
            run([go, "mod", "download", "golang.org/x/text@v0.34.0"], cwd=workspace, **env)
        elif number == 27:
            run([go, "mod", "download"], cwd=workspace / "_examples", **env)
            run([go, "generate", "./todo"], cwd=workspace / "_examples", **env)
        elif number == 29:
            run([go, "test", "-mod=readonly", "-run", "^$", "./caddyconfig/httpcaddyfile"],
                cwd=workspace, **env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*")
    args = parser.parse_args()
    tasks = {p.parent.name: p.parent for p in (ROOT / "tasks").glob("*/task.yaml")}
    unknown = set(args.tasks) - tasks.keys()
    if unknown:
        parser.error(f"unknown tasks: {', '.join(sorted(unknown))}")
    failed = []
    for name in sorted(args.tasks or tasks.keys(), key=lambda s: int(s.split("_", 1)[0][1:])):
        folder = tasks[name]
        print(f"Prepare {name}", flush=True)
        try:
            prepare_task(folder, yaml.safe_load((folder / "task.yaml").read_text()))
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            print(f"ERROR {name}: {error}", flush=True)
            failed.append(name)
    if failed:
        parser.exit(1, f"Preparation failed: {', '.join(failed)}\n")
    print("Preparation complete. Native JVM/.NET dependencies are resolved on the first validation.")


if __name__ == "__main__":
    main()
