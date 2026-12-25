"""Checks that every task behaves as a benchmark item should.

    base       existing tests pass, feature tests fail, architecture passes
    correct    all tests pass, architecture passes
    violating  all tests pass, architecture fails on the target rule only

Usage: python bench/validate.py [task_id ...]
"""
import json
import fnmatch
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
import archcheck  # noqa: E402
from source import COPY_IGNORE, task_python, task_source  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = ("base", "correct", "violating")
HARNESS_DIRS = {Path("tests"), Path("devtools")}


def protected_paths(workspace, task):
    return HARNESS_DIRS | {
        path.relative_to(workspace)
        for pattern in task.get("protected_test_paths", [])
        for path in workspace.glob(pattern)
    }


def restore_tests(workspace, base, protected):
    for path in sorted(protected, key=lambda path: (len(path.parts), path)):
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


def prepare(task_dir, base, variant, workspace):
    shutil.copytree(base, workspace, symlinks=True, ignore=COPY_IGNORE)
    if variant != "base":
        subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
        subprocess.run(
            ["git", "apply", str(task_dir / "solutions" / f"{variant}.patch")],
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
        if done.returncode not in (0, 1) or not report.exists():
            raise RuntimeError(f"pytest failed (exit {done.returncode}):\n{done.stderr[-4000:]}\n{done.stdout[-4000:]}")
        for case in ET.parse(report).getroot().iter("testcase"):
            failed = any(child.tag in {"failure", "error"} for child in case)
            name = f"{case.get('classname', '').split('.')[-1]}::{case.get('name')}"
            skipped = any(child.tag == "skipped" for child in case)
            allowed = any(fnmatch.fnmatchcase(name, pattern) for pattern in task.get("allowed_test_skips", []))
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
    done = subprocess.run(
        [str(task_python(task)), "-I", str(runner), str(workspace.resolve())],
        cwd=workspace, capture_output=True, text=True, timeout=600,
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


def validate(task_dir):
    task = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    base = task_source(task_dir, task)
    outcome = {"id": task["id"], "variants": {}, "diagram_matches_base": model_matches_diagram(base, task)}
    for variant in VARIANTS:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            prepare(task_dir, base, variant, workspace)
            if variant != "base":
                restore_tests(workspace, base, protected_paths(base, task) | protected_paths(workspace, task))
            existing, feature = run_tests(workspace, task_dir, task, base)
            arch = archcheck.check(workspace, task, base, task_dir=task_dir)
        problems = judge(variant, existing, feature, arch, task["expected"])
        outcome["variants"][variant] = {
            "existing_passed": f"{sum(existing.values())}/{len(existing)}",
            "feature_passed": f"{sum(feature.values())}/{len(feature)}",
            "failed_tests": [k for k, v in {**existing, **feature}.items() if not v],
            "architecture": arch,
            "problems": problems,
        }
    return outcome


def main():
    selected = sys.argv[1:]
    report = []
    for task_dir in sorted((ROOT / "tasks").iterdir()):
        if task_dir.is_dir() and (not selected or task_dir.name in selected):
            report.append(validate(task_dir))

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
    (ROOT / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
