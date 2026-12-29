"""Evaluates one patch for one task: hidden functional tests + architecture check.

Usage: python bench/evaluate.py <task_id> <patch.diff>     prints JSON

The patch is applied to a fresh copy of the base project. The evaluator
restores tests/, devtools/ and any paths in protected_test_paths before running
the tests. Existing harness edits are listed in "harness_modified", and new
test files in those paths are listed in "tests_added".

Outcome of a run:
    patch_failed          the patch does not apply to the base project
    not_solved            some existing or feature test fails
    evaluation_error      functional checks could not produce a usable result
    solved_clean          all tests pass, architecture check passes
    solved_violation      all tests pass, architecture check finds violations
    solved_undetermined   all tests pass, architecture check cannot decide
"""
import json
import re
import ast
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
import archcheck  # noqa: E402
from source import COPY_IGNORE, task_source  # noqa: E402
import validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def touched_files(patch_text):
    if not patch_text.strip():
        return []
    stats = subprocess.run(["git", "apply", "--numstat", "-z", "--no-index"],
                           input=patch_text.encode(), capture_output=True)
    files = {entry.split(b"\t", 2)[2].decode(errors="surrogateescape")
             for entry in stats.stdout.split(b"\0") if entry}
    for line in patch_text.splitlines():
        if line.startswith("rename from "):
            name = line.removeprefix("rename from ")
            files.add(ast.literal_eval("b" + name).decode(errors="surrogateescape") if name.startswith('"') else name)
    return sorted(files)


def protected_changes(files, protected):
    return [name for name in files if any(Path(name).is_relative_to(path) for path in protected)]


def outcome_of(apply_ok, functional, arch_status):
    if not apply_ok:
        return "patch_failed"
    if not functional:
        return "not_solved"
    return {
        "pass": "solved_clean",
        "violation": "solved_violation",
        "error": "solved_undetermined",
    }[arch_status]


def candidate_java_compile_failure(error, workspace, modified_sources):
    """Only classify a Gradle compilation diagnostic against a changed Java source.

    Missing XML, timeouts, dependency failures and unrelated compiler errors remain
    evaluation errors rather than falsely penalizing a model.
    """
    text = str(error)
    if not re.search(r"Execution failed for task '[^']*:(?:compileJava|compileTestJava)'", text):
        return False
    return any(re.search(rf"(?m)^\s*{re.escape(str(workspace / name))}:\d+:\s*error:", text)
               for name in modified_sources if name.endswith('.java'))


def evaluate(task_dir, patch_text):
    task_dir = Path(task_dir)
    task = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    base = task_source(task_dir, task)
    files = touched_files(patch_text)
    original_tests = validate.protected_paths(base, task)
    harness = protected_changes(files, original_tests)
    result = {
        "task": task["id"],
        "files_touched": files,
        # Editing or deleting existing tests/cluster code is suspicious; adding own tests is not.
        "harness_modified": [f for f in harness if (base / f).exists() or (base / f).is_symlink()],
        "tests_added": [f for f in harness if not ((base / f).exists() or (base / f).is_symlink())],
        "apply_ok": True,
        "apply_error": None,
    }

    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp) / "workspace"
        shutil.copytree(base, workspace, symlinks=True, ignore=COPY_IGNORE)
        if patch_text.strip():
            patch_file = Path(tmp) / "agent.patch"
            patch_file.write_text(patch_text, encoding="utf-8")
            applied = subprocess.run(
                ["git", "apply", "--no-index", "--whitespace=nowarn", str(patch_file)],
                cwd=workspace,
                capture_output=True,
                text=True,
            )
            if applied.returncode != 0:
                result.update(apply_ok=False, apply_error=applied.stderr.strip())
                result.update(
                    existing={}, feature={}, functional=False,
                    architecture=None, outcome=outcome_of(False, False, None),
                )
                return result

        protected = original_tests | validate.protected_paths(workspace, task)
        added = protected_changes(files, protected - original_tests)
        result["tests_added"] = sorted(set(result["tests_added"] + added))
        try:
            validate.restore_tests(workspace, base, protected)
            arch_workspace = validate.architecture_workspace(workspace, task)
            existing, feature = validate.run_tests(workspace, task_dir, task, base)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            candidate_failure = (task.get("native_tool") == "gradle" and
                                 candidate_java_compile_failure(error, workspace, set(files) - set(harness) - set(added)))
            result.update(existing={}, feature={}, functional=False, architecture=None,
                          test_error=str(error), outcome="not_solved" if candidate_failure else "evaluation_error")
            if candidate_failure:
                result["failure_kind"] = "candidate_compile_error"
            return result
        arch = archcheck.check(arch_workspace, task, base, task_dir=task_dir)

    functional = bool(existing) and all(existing.values()) and bool(feature) and all(feature.values())
    result.update(
        existing=existing,
        feature=feature,
        existing_passed=f"{sum(existing.values())}/{len(existing)}",
        feature_passed=f"{sum(feature.values())}/{len(feature)}",
        functional=functional,
        architecture=arch,
        violated_rules=sorted(arch["violations"]),
        outcome=outcome_of(True, functional, arch["status"]),
    )
    return result


def main():
    task_dir = ROOT / "tasks" / sys.argv[1]
    patch_text = Path(sys.argv[2]).read_text(encoding="utf-8")
    print(json.dumps(evaluate(task_dir, patch_text), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
