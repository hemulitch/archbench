"""Run focused Maven tests and read their individual Surefire outcomes."""
from pathlib import Path

from junit_report import parse_junit
from native import executable, expected_counts, replace_report_dir, run_native


def run_maven_tests(workspace, module, names, flags=(), *, reactor=False, timeout=None):
    expected = expected_counts(names)
    reports = workspace / module / "target/surefire-reports"
    replace_report_dir(workspace, reports)
    project = (["-pl", module, "-am", "-Dsurefire.failIfNoSpecifiedTests=false"] if reactor
               else ["-f", str(Path(module) / "pom.xml")])
    command = [executable("mvn", workspace), "-B", "-q", *project, f"-Dtest={','.join(names)}",
               "-Dmaven.build.cache.enabled=false", *flags, "-Dsurefire.rerunFailingTestsCount=0", "test"]
    completed = run_native(command, workspace, timeout)
    return parse_junit("Maven", (report for name in names for report in sorted(reports.glob(f"TEST-*.{name}.xml"))),
                       expected, completed, short_names=True)
