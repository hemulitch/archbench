"""Execute selected tests with an upstream Gradle wrapper."""
import os
import subprocess
import xml.etree.ElementTree as ET


def run_gradle_tests(workspace, module, names, *, suite="test", flags=(), reports_dir=None, timeout=540):
    module_path = workspace / module
    task = f":{module.replace('/', ':')}:{suite}" if module else f":{suite}"
    gradle = os.environ.get("ARCHBENCH_GRADLE", str(workspace / "gradlew"))
    command = [gradle, "--console=plain", *flags, task]
    for name in names:
        command.extend(["--tests", name])
    reports = module_path / (reports_dir or f"build/test-results/{suite}")
    for name in names:
        (reports / f"TEST-{name}.xml").unlink(missing_ok=True)
    completed = subprocess.run(command, cwd=workspace, capture_output=True,
                               text=True, timeout=timeout)
    results = {}
    seen = set()
    for name in names:
        report = reports / f"TEST-{name}.xml"
        if not report.is_file():
            continue
        for case in ET.parse(report).getroot().iter("testcase"):
            if case.find("skipped") is not None:
                continue
            seen.add(name)
            key = f"{name}::{case.get('name')}"
            passed = all(case.find(tag) is None for tag in ("error", "failure", "flakyFailure"))
            results[key] = results.get(key, True) and passed
    if seen != set(names) or (completed.returncode and all(results.values())):
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"Gradle exit {completed.returncode}, missing tests {sorted(set(names) - seen)}\n{detail}")
    return results
