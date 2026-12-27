"""Execute selected tests with a restored upstream Gradle wrapper or host override."""
from junit_report import parse_junit
from native import BENCH, expected_counts, gradle_launcher, replace_report_dir, run_native


def run_gradle_tests(workspace, module, names, *, suite="test", flags=(), reports_dir=None, timeout=None):
    expected = expected_counts(names)
    task = f":{module.replace('/', ':')}:{suite}" if module else f":{suite}"
    command = [gradle_launcher(workspace), "--console=plain", "--no-daemon",
               "-I", str(BENCH / "gradle_test_execution.gradle"), *flags, task]
    for name in names:
        command.extend(["--tests", name])
    reports = workspace / module / (reports_dir or f"build/test-results/{suite}")
    replace_report_dir(workspace, reports)
    completed = run_native(command, workspace, timeout)
    return parse_junit("Gradle", (reports / f"TEST-{name}.xml" for name in names
                                if (reports / f"TEST-{name}.xml").is_file()), expected, completed)
