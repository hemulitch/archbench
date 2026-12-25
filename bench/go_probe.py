"""Run focused Go tests and load benchmark-owned fixtures into a copied workspace."""
import json
import re
import subprocess


from fixtures import install_fixture


def run_go_tests(workspace, package, names):
    arguments = ["go", "test", "-json", "-count=1", "-run",
                 "^(" + "|".join(map(re.escape, names)) + ")$", package]
    completed = subprocess.run(arguments, cwd=workspace, capture_output=True,
                               text=True, timeout=540)
    results = {}
    for line in completed.stdout.splitlines():
        event = json.loads(line)
        test = event.get("Test")
        action = event.get("Action")
        if test in names and action in {"pass", "fail", "skip"}:
            results[test] = action == "pass"
    if set(results) != set(names) or (completed.returncode and all(results.values())):
        raise RuntimeError(completed.stderr.strip() or completed.stdout.strip())
    return results


def feature_result(workspace, package, fixture, existing, feature):
    with install_fixture(workspace / package, fixture):
        results = run_go_tests(workspace, package, (*existing, feature))
    return {"existing": {name: results[name] for name in existing},
            "feature": {feature: results[feature]}}


def architecture_result(workspace, package, fixture, name, violation):
    with install_fixture(workspace / package, fixture):
        results = run_go_tests(workspace, package, (name,))
    return [] if results[name] else [violation]
