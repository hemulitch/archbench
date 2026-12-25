"""Run focused Maven tests and read their individual Surefire outcomes."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def run_maven_tests(workspace, module, names, flags=(), *, reactor=False, timeout=540):
    reports = workspace / module / "target/surefire-reports"
    for name in names:
        for report in reports.glob(f"TEST-*.{name}.xml"):
            report.unlink()
    project = (["-pl", module, "-am", "-Dsurefire.failIfNoSpecifiedTests=false"] if reactor
               else ["-f", str(Path(module) / "pom.xml")])
    command = ["mvn", "-B", "-q", *project, f"-Dtest={','.join(names)}",
               "-Dmaven.build.cache.enabled=false", *flags, "test"]
    completed = subprocess.run(command, cwd=workspace, capture_output=True,
                               text=True, timeout=timeout)
    results = {}
    seen = set()
    for name in names:
        for report in reports.glob(f"TEST-*.{name}.xml"):
            for case in ET.parse(report).getroot().iter("testcase"):
                key = f"{case.get('classname')}::{case.get('name')}"
                if case.find("skipped") is not None:
                    continue
                seen.add(name)
                results[key] = all(case.find(tag) is None for tag in ("error", "failure"))
    if seen != set(names) or (completed.returncode and all(results.values())):
        detail = (completed.stderr or completed.stdout).strip()
        missing = sorted(set(names) - seen)
        raise RuntimeError(f"Maven exit {completed.returncode}, missing tests {missing}\n{detail}".rstrip())
    return results
