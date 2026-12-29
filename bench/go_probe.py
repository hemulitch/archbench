"""Run focused Go tests and load benchmark-owned fixtures into a copied workspace."""
import json
import re

from fixtures import install_fixture
from native import TestRunError, detail, executable, results_of, run_native


def parse_go(names, completed):
    outcomes = {"pass": "pass", "fail": "failure", "skip": "skip"}
    records = []
    package_status = []
    try:
        for line in completed.stdout.splitlines():
            event = json.loads(line)
            test, action = event.get("Test", ""), event.get("Action")
            if action == "output" and event.get("Output", "").startswith(("panic:", "fatal error:")):
                raise TestRunError(f"Go test process crashed:\n{detail(completed)}")
            if not test and action in outcomes:
                package_status.append(action)
            if test in names and action in outcomes:
                records.append((test, test, outcomes[action]))
            elif test.partition("/")[0] in names and action == "skip":
                raise TestRunError(f"Go: skip: {test}")
    except (json.JSONDecodeError, AttributeError) as error:
        raise TestRunError(f"Go: invalid test output: {error}\n{detail(completed)}") from error
    results = results_of("Go", dict.fromkeys(names, 1), records, completed)
    if package_status != ["pass" if all(results.values()) else "fail"]:
        raise TestRunError(f"Go: inconsistent package outcome: {package_status}\n{detail(completed)}")
    return results


def run_go_tests(workspace, package, names):
    arguments = [executable("go", workspace), "test", "-json", "-count=1", "-run",
                 "^(" + "|".join(map(re.escape, names)) + ")$", package]
    return parse_go(names, run_native(arguments, workspace))


def feature_result(workspace, package, fixture, existing, feature):
    with install_fixture(workspace / package, fixture):
        results = run_go_tests(workspace, package, (*existing, feature))
    return {"existing": {name: results[name] for name in existing},
            "feature": {feature: results[feature]}}


def architecture_result(workspace, package, fixture, name, violation):
    with install_fixture(workspace / package, fixture):
        results = run_go_tests(workspace, package, (name,))
    return [] if results[name] else [violation]
