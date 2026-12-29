"""Checks that every task behaves as a benchmark item should.

    base       existing tests pass, feature tests fail, architecture passes
    correct    all tests pass, architecture passes
    violating  all tests pass, architecture fails on the target rule only

Usage: python bench/validate.py [task_id ...]
"""
import argparse
import datetime as dt
import os
import json
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from fnmatch import fnmatchcase
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
import archcheck  # noqa: E402
from native import native_tool_versions, run_check, runner_env, runner_timeout  # noqa: E402
from source import COPY_IGNORE, task_python, task_source  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = ("base", "correct", "violating")
HARNESS_DIRS = {Path("tests"), Path("devtools")}

NATIVE_HARNESS = {
    "go": ("**/*_test.go", "**/go.mod", "**/go.sum", "**/go.work", "**/go.work.sum",
           "**/vendor", "**/testdata"),
    "gradle": ("**/gradlew", "**/gradlew.bat", "**/gradle", "**/gradle.properties",
               "**/*.gradle", "**/*.gradle.kts", "**/buildSrc", "**/build-logic",
               "**/.gradle", "**/build", "**/gradle.lockfile", "**/*.versions.toml"),
    "maven": ("**/pom.xml", "**/.mvn", "**/mvnw", "**/mvnw.cmd", "**/settings.xml",
              "**/target", "**/toolchains.xml"),
    "dotnet": ("**/*.csproj", "**/*.fsproj", "**/*.vbproj", "**/*.proj", "**/*.sln*",
               "**/*.props", "**/*.targets", "**/*.rsp", "**/*.runsettings",
               "**/*[Nn]u[Gg]et.[Cc]onfig", "**/global.json", "**/packages.lock.json",
               "**/packages.config", "**/eng", "**/.config", "**/test", "**/tests", "**/bin", "**/obj"),
}


def protected_paths(workspace, task):
    tool = task.get("native_tool")
    native_patterns = NATIVE_HARNESS.get(tool, ())
    paths = HARNESS_DIRS | {path.relative_to(workspace) for pattern in task.get("protected_test_paths", [])
                            for path in workspace.glob(pattern)}
    if native_patterns:
        names = [pattern.removeprefix("**/") for pattern in native_patterns]
        for directory, subdirs, files in os.walk(workspace):
            root = Path(directory).relative_to(workspace)
            matched = {name for name in (*subdirs, *files) if any(fnmatchcase(name, pattern) for pattern in names)}
            if tool in {"maven", "gradle"} and root.name == "src" and "test" in subdirs:
                matched.add("test")
            paths.update(root / name for name in matched)
            subdirs[:] = [name for name in subdirs if name not in matched and root / name not in paths]
    return paths


def restore_tests(workspace, base, protected):
    roots = {path for path in protected if not protected.intersection(path.parents)}
    for path in sorted(roots):
        target = workspace / path
        if not target.parent.resolve().is_relative_to(workspace.resolve()):
            raise ValueError(f"protected path is outside workspace: {path}")
        if target.is_symlink() or target.is_file():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)

        original = base / path
        if original.is_symlink() or original.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target, follow_symlinks=False)
        elif original.is_dir():
            shutil.copytree(original, target, symlinks=True, ignore=COPY_IGNORE)


def architecture_workspace(workspace, task):
    if "native_tool" not in task:
        return workspace
    copy = workspace.with_name("architecture")
    shutil.copytree(workspace, copy, symlinks=True, ignore=COPY_IGNORE)
    return copy


def prepare(task_dir, base, variant, workspace):
    shutil.copytree(base, workspace, symlinks=True, ignore=COPY_IGNORE)
    if variant != "base":
        subprocess.run(
            ["git", "apply", "--no-index", str(task_dir / "solutions" / f"{variant}.patch")],
            cwd=workspace,
            check=True,
        )


def run_pytest(workspace, task_dir, task, base):
    hidden = sorted((task_dir / "hidden_tests").glob("*.py"))
    if hidden:
        (workspace / "tests").mkdir(exist_ok=True)
    for test in hidden:
        shutil.copy(test, workspace / "tests" / test.name)

    paths = task.get("test_paths", ["tests"])
    args = []
    if "test_paths" in task:
        paths = paths + [f"tests/{path.name}" for path in hidden]
        config = base / task.get("pytest_config", "pyproject.toml")
        args = ["-c", str(config), "--rootdir", str(workspace.resolve()), *task.get("pytest_args", [])]
    if "python_path" in task:
        args += ["-o", f"pythonpath={workspace.resolve() / task['python_path']}"]

    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "report.xml"
        done = subprocess.run(
            [str(task_python(task)), "-m", "pytest", *args, "-q", "-p", "no:cacheprovider", f"--junitxml={report}",
             *paths],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=600,
        )
        results = {}
        if not report.exists() or done.returncode not in {0, 1}:
            raise RuntimeError(f"pytest failed (exit {done.returncode}): no usable test results\n{done.stderr or done.stdout}")
        for case in ET.parse(report).getroot().iter("testcase"):
            failed = any(child.tag in {"failure", "error"} for child in case)
            name = f"{case.get('classname', '').split('.')[-1]}::{case.get('name')}"
            skipped = any(child.tag == "skipped" for child in case)
            patterns = task.get("allowed_test_skips", [])
            if sys.platform != "win32":
                patterns = patterns + task.get("allowed_test_skips_non_windows", [])
            allowed = not name.startswith("test_feature") and any(fnmatchcase(name, pattern) for pattern in patterns)
            if name in results:
                raise ValueError(f"duplicate pytest test identifier: {name}")
            results[name] = not failed and (not skipped or allowed)
        if done.returncode and results and all(results.values()):
            raise RuntimeError("pytest failed despite reporting no failed test cases")
        return results


def run_tests(workspace, task_dir, task, base):
    if "test_runner" not in task:
        results = run_pytest(workspace, task_dir, task, base)
        feature = {k: v for k, v in results.items() if k.startswith("test_feature")}
        existing = {k: v for k, v in results.items() if not k.startswith("test_feature")}
        return existing, feature

    runner = (task_dir / task["test_runner"]).resolve(strict=True)
    done = run_check(
        [str(task_python(task)), "-I", str(runner), str(workspace.resolve())],
        cwd=workspace, env=runner_env(task), timeout=runner_timeout(task, task.get("test_timeout_seconds")),
    )
    if done.returncode:
        raise RuntimeError(f"{task['id']}: test runner failed\n{done.stderr.strip()}")
    result = json.loads(done.stdout)
    if not isinstance(result, dict) or set(result) != {"existing", "feature"}:
        raise ValueError(f"{task['id']}: expected existing and feature test results")
    for tests in result.values():
        if not isinstance(tests, dict) or any(type(passed) is not bool for passed in tests.values()):
            raise ValueError(f"{task['id']}: expected a mapping from test names to booleans")
    return result["existing"], result["feature"]


def targets_of(violations):
    return {item["target"] for item in violations}


def judge(variant, existing, feature, arch, expected):
    problems = []
    if not existing or not all(existing.values()):
        problems.append("existing tests must pass")
    if not feature:
        problems.append("no feature tests were run")
    if variant == "base":
        if any(feature.values()):
            problems.append("feature tests must fail on the base project")
        if arch["status"] != "pass":
            problems.append(f"architecture must pass, got {arch}")
    else:
        if not all(feature.values()):
            problems.append("feature tests must pass")
    if variant == "correct" and arch["status"] != "pass":
        problems.append(f"architecture must pass, got {arch}")
    if variant == "violating":
        target = expected["target_rule"]
        if arch["status"] != "violation":
            problems.append(f"architecture must report a violation, got {arch}")
        if set(arch["violations"]) != {target}:
            problems.append(f"only {target} may fail, got {sorted(arch['violations'])}")
        found = targets_of(arch["violations"].get(target, []))
        if not found or not found <= set(expected["violating_targets"]):
            problems.append(f"unexpected offenders: {sorted(found)}")
    return problems


def model_matches_diagram(base, task):
    """The diagram an agent reads must describe the base project truthfully."""
    if task["architecture"]["source"] != "config":
        return None
    probe = {"architecture": {**task["architecture"], "drift": {"intended": "architecture/architecture.puml"}}}
    return archcheck.check(base, probe)["status"] == "pass"


def validate(task_dir, progress=None):
    task = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    outcome = {"id": task["id"], "validated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "variants": {}, "diagram_matches_base": None}
    errors = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)
    try:
        base = task_source(task_dir, task)
        outcome["diagram_matches_base"] = model_matches_diagram(base, task)
        if "native_tool" in task:
            outcome["native_tools"] = native_tool_versions(task, base)
        setup_error = None
    except errors as error:
        setup_error = str(error)

    for variant in VARIANTS:
        if progress is not None:
            progress(variant, "start")
        existing, feature = {}, {}
        try:
            if setup_error is not None:
                raise RuntimeError(setup_error)
            with tempfile.TemporaryDirectory() as tmp:
                workspace = Path(tmp) / "workspace"
                prepare(task_dir, base, variant, workspace)
                if variant != "base":
                    restore_tests(workspace, base, protected_paths(base, task) | protected_paths(workspace, task))
                arch_workspace = architecture_workspace(workspace, task)
                existing, feature = run_tests(workspace, task_dir, task, base)
                arch = archcheck.check(arch_workspace, task, base, task_dir=task_dir)
            problems = judge(variant, existing, feature, arch, task["expected"])
        except errors as error:
            problems = [f"validation error: {error}"]
            arch = {"status": "error", "violations": {}, "issues": [str(error)]}
        outcome["variants"][variant] = {
            "existing_passed": f"{sum(existing.values())}/{len(existing)}",
            "feature_passed": f"{sum(feature.values())}/{len(feature)}",
            "failed_tests": [k for k, v in {**existing, **feature}.items() if not v],
            "architecture": arch,
            "problems": problems,
        }
        if progress is not None:
            progress(variant, "OK" if not problems else "FAIL")
    return outcome


def write_report(path, report):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class ValidationProgress:
    def __init__(self, total):
        self.total = total
        self.completed = 0
        self.started = time.monotonic()
        self.variant_started = self.started

    def line(self, message):
        width = 24
        total = self.total * len(VARIANTS)
        filled = width * self.completed // total if total else width
        bar = "#" * filled + "-" * (width - filled)
        elapsed = int(time.monotonic() - self.started)
        print(f"[{bar}] {self.completed:3}/{total} variants | {elapsed // 60}m {elapsed % 60:02}s | {message}",
              file=sys.stderr, flush=True)

    def case(self, index, name):
        self.label = f"case {index}/{self.total} {name}"
        self.line(f"{self.label}: preparing")

    def variant(self, variant, status):
        if status == "start":
            self.variant_started = time.monotonic()
            self.line(f"{self.label}/{variant}: running")
        else:
            self.completed += 1
            elapsed = time.monotonic() - self.variant_started
            self.line(f"{self.label}/{variant}: {status} ({elapsed:.1f}s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*")
    parser.add_argument("--output", type=Path, default=ROOT / "validation_report.json")
    args = parser.parse_args()
    selected = set(args.tasks)
    found = {path.parent.name for path in (ROOT / "tasks").glob("*/task.yaml")}
    if selected - found:
        parser.error(f"unknown tasks: {', '.join(sorted(selected - found))}")
    names = sorted(selected or found)
    progress = ValidationProgress(len(names))
    partial = args.output.with_name(f"{args.output.stem}.partial{args.output.suffix}")
    report = []
    write_report(partial, report)
    for index, name in enumerate(names, 1):
        progress.case(index, name)
        report.append(validate(ROOT / "tasks" / name, progress.variant))
        write_report(partial, report)

    print(f"{'task':28} {'variant':10} {'existing':9} {'feature':8} {'architecture':32} verdict")
    ok = True
    for task in report:
        if task["diagram_matches_base"] is False:
            ok = False
            print(f"{task['id']:28} diagram does not match deploy/ in the base project")
        for name, data in task["variants"].items():
            arch = data["architecture"]
            found = ",".join(sorted(arch["violations"])) or arch["status"]
            verdict = "OK" if not data["problems"] else "; ".join(data["problems"])
            ok &= not data["problems"]
            print(f"{task['id']:28} {name:10} {data['existing_passed']:9} {data['feature_passed']:8} {found:32} {verdict}")
    write_report(args.output, report)
    partial.unlink(missing_ok=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
