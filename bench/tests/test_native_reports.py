import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotnet_probe import parse_trx  # noqa: E402
from go_probe import parse_go  # noqa: E402
from junit_report import parse_junit  # noqa: E402
from native import TestRunError as NativeTestError, runner_timeout  # noqa: E402


def completed(code=0, stdout=""):
    return subprocess.CompletedProcess(["runner"], code, stdout, "")


@pytest.mark.parametrize("status", ["pass", "failure", "skip", "missing", "error"])
def test_go_distinguishes_test_outcomes(status):
    events = [{"Test": "TestOne", "Action": "pass"}]
    if status != "missing":
        action = {"pass": "pass", "failure": "fail", "skip": "skip", "error": "output"}[status]
        events.append({"Test": "TestTwo", "Action": action, "Output": "panic: runtime error"})
    code = int(status in {"failure", "error"})
    events.append({"Action": "fail" if code else "pass"})
    process = completed(code, "\n".join(json.dumps(event) for event in events))
    if status in {"pass", "failure"}:
        assert parse_go(("TestOne", "TestTwo"), process) == {"TestOne": True, "TestTwo": status == "pass"}
    else:
        with pytest.raises(NativeTestError, match={"skip": "skip:", "missing": "missing", "error": "crashed"}[status]):
            parse_go(("TestOne", "TestTwo"), process)


@pytest.mark.parametrize("runner", ["Gradle", "Maven"])
@pytest.mark.parametrize(("second", "code", "problem"), [
    ('<testcase classname="pkg.Sample" name="two"/>', 0, None),
    ('<testcase classname="pkg.Sample" name="two"><failure type="java.lang.AssertionError"/></testcase>', 1, None),
    ('<testcase classname="pkg.Sample" name="two"><skipped/></testcase>', 0, "skip:"),
    ('', 0, "missing"),
    ('<testcase classname="pkg.Sample" name="two"><error type="java.io.IOException"/></testcase>', 1, "error:"),
    ('<testcase classname="pkg.Sample" name="two"><failure type="java.io.IOException"/></testcase>', 1, "error:"),
    ('<testcase classname="pkg.Sample" name="two"/>', 1, "unexpected exit"),
])
def test_junit_requires_every_case_in_the_selected_class(tmp_path, runner, second, code, problem):
    path = tmp_path / "TEST-pkg.Sample.xml"
    path.write_text(f'<testsuite><testcase classname="pkg.Sample" name="one"/>{second}</testsuite>')
    maven = runner == "Maven"
    expected = {"Sample" if maven else "pkg.Sample": 2}
    if problem:
        with pytest.raises(NativeTestError, match=problem):
            parse_junit(runner, (path,), expected, completed(code), short_names=maven)
    else:
        assert parse_junit(runner, (path,), expected, completed(code), short_names=maven) == {
            "pkg.Sample::one": True, "pkg.Sample::two": code == 0,
        }


@pytest.mark.parametrize(("outcome", "stack", "code", "problem"), [
    ("Passed", "", 0, None),
    ("Failed", "at Xunit.Assert.Equal", 1, None),
    ("NotExecuted", "", 0, "skip:"),
    (None, "", 0, "missing Two"),
    ("Failed", "System.IO.IOException", 1, "error:"),
    ("Passed", "", 1, "unexpected exit"),
])
def test_trx_accounts_for_each_requested_test(tmp_path, outcome, stack, code, problem):
    second = (f'<UnitTestResult testId="2" testName="Two" outcome="{outcome}">'
              f'<Output><ErrorInfo><StackTrace>{stack}</StackTrace></ErrorInfo></Output></UnitTestResult>') if outcome else ''
    report = tmp_path / "tests.trx"
    report.write_text(f'''<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010">
      <Results><UnitTestResult testId="1" testName="One" outcome="Passed"/>{second}</Results>
      <TestDefinitions>
        <UnitTest id="1"><TestMethod className="Test.Example" name="One"/></UnitTest>
        <UnitTest id="2"><TestMethod className="Test.Example" name="Two"/></UnitTest>
      </TestDefinitions>
      <ResultSummary outcome="Completed"/>
    </TestRun>''')
    expected = {"One": 1, "Two": 1}
    if problem:
        with pytest.raises(NativeTestError, match=problem):
            parse_trx(report, expected, completed(code))
    else:
        assert parse_trx(report, expected, completed(code)) == {"One": True, "Two": code == 0}


def test_native_supervisor_allows_native_timeout_to_expire_first():
    assert runner_timeout({"native_tool": "go"}, fallback=60) == 600
    assert runner_timeout({"native_tool": "go"}, override=60) == 600
    assert runner_timeout({"native_tool": "gradle", "native_timeout_seconds": 1140}, fallback=60) == 1200
    assert runner_timeout({}, fallback=60) == 60


def test_gradle_requires_a_fresh_report(tmp_path, monkeypatch):
    import gradle_probe

    reports = tmp_path / "server/build/test-results/test"
    reports.mkdir(parents=True)
    (reports / "TEST-pkg.Sample.xml").write_text(
        '<testsuite><testcase classname="pkg.Sample" name="one"/></testsuite>'
    )
    monkeypatch.setenv("ARCHBENCH_EXPECTED_TEST_COUNTS", '{"pkg.Sample": 1}')
    monkeypatch.delenv("ARCHBENCH_GRADLE", raising=False)

    def no_tests(command, workspace, timeout):
        assert workspace == tmp_path
        assert command[0] == str(tmp_path / "gradlew")
        assert "--tests" in command
        assert not reports.exists()
        return completed()

    monkeypatch.setattr(gradle_probe, "run_native", no_tests)
    with pytest.raises(NativeTestError, match="missing pkg.Sample"):
        gradle_probe.run_gradle_tests(tmp_path, "server", ("pkg.Sample",))


def test_focused_maven_invocation_disables_surefire_retries(tmp_path, monkeypatch):
    import maven_probe

    monkeypatch.setenv("ARCHBENCH_EXPECTED_TEST_COUNTS", '{"Example": 1}')
    monkeypatch.setattr(maven_probe, "executable", lambda name, workspace: "/tools/mvn")

    def run(command, workspace, timeout):
        assert "-Dsurefire.rerunFailingTestsCount=0" in command
        reports = workspace / "module/target/surefire-reports"
        reports.mkdir(parents=True)
        (reports / "TEST-pkg.Example.xml").write_text(
            '<testsuite><testcase classname="pkg.Example" name="one">'
            '<failure type="org.opentest4j.AssertionFailedError"/></testcase></testsuite>'
        )
        return completed(1)

    monkeypatch.setattr(maven_probe, "run_native", run)
    assert maven_probe.run_maven_tests(tmp_path, "module", ("Example",)) == {"pkg.Example::one": False}


def test_runner_picks_case_jdk(monkeypatch):
    from native import runner_env

    monkeypatch.setenv("JAVA_HOME", "/host/java")
    monkeypatch.setenv("ARCHBENCH_JAVA_17_HOME", "/jdk17")
    monkeypatch.setenv("ARCHBENCH_JAVA_21_HOME", "/jdk21")
    monkeypatch.delenv("JAVA_VERSION", raising=False)
    spring = runner_env({"native_tool": "gradle", "native_java_version": "17"})
    assert spring["JAVA_HOME"] == "/jdk17"
    assert spring["PATH"].split(":")[0] == "/jdk17/bin"
    assert spring["JAVA_VERSION"] == "17"
    assert runner_env({"native_tool": "maven"})["JAVA_HOME"] == "/jdk21"
    assert runner_env({"native_tool": "go"})["JAVA_HOME"] == "/host/java"


def test_runner_picks_case_dotnet(monkeypatch):
    from native import runner_env

    monkeypatch.setenv("DOTNET_ROOT", "/host/dotnet")
    monkeypatch.setenv("ARCHBENCH_DOTNET_8_ROOT", "/dotnet8")
    monkeypatch.setenv("ARCHBENCH_DOTNET_10_ROOT", "/dotnet10")
    ef = runner_env({"native_tool": "dotnet", "native_dotnet_version": "8"})
    assert ef["DOTNET_ROOT"] == "/dotnet8"
    assert ef["PATH"].split(":")[0] == "/dotnet8"
    mass = runner_env({"native_tool": "dotnet", "native_dotnet_version": "10"})
    assert mass["DOTNET_ROOT"] == "/dotnet10"
    assert runner_env({"native_tool": "go"})["DOTNET_ROOT"] == "/host/dotnet"


def test_agent_toolchain_does_not_expose_evaluator_metadata(monkeypatch, tmp_path):
    from native import runner_env
    from run_agent import agent_env

    monkeypatch.setenv("ARCHBENCH_JAVA_17_HOME", "/jdk17")
    monkeypatch.setenv("ARCHBENCH_EXPECTED_TEST_COUNTS", '{"inherited.secret.Test": 1}')
    monkeypatch.setenv("ARCHBENCH_NATIVE_TIMEOUT", "999")
    task = {"native_tool": "gradle", "native_java_version": "17",
            "native_test_counts": {"hidden.FeatureTest": 1}}
    agent = agent_env(tmp_path / "bin", task)
    assert agent["JAVA_HOME"] == "/jdk17"
    assert "ARCHBENCH_EXPECTED_TEST_COUNTS" not in agent
    assert "ARCHBENCH_NATIVE_TIMEOUT" not in agent
    assert "ARCHBENCH_EXPECTED_TEST_COUNTS" not in agent_env(tmp_path / "bin")
    assert json.loads(runner_env(task)["ARCHBENCH_EXPECTED_TEST_COUNTS"]) == {"hidden.FeatureTest": 1}


@pytest.mark.parametrize(("message", "expected"), [
    ("Execution failed for task ':caffeine:compileJava'.\n{path}:84: error: no suitable method", True),
    ("Execution failed for task ':caffeine:compileJava'.\n{path}:103: error: [NullAway] dereference", True),
    ("Execution failed for task ':caffeine:compileJava'.\nRead timed out", False),
    ("Execution failed for task ':caffeine:test'.\n{path}:84: error: no suitable method", False),
    ("Execution failed for task ':caffeine:compileJava'.\n{other}:84: error: no suitable method", False),
])
def test_candidate_compilation_error_requires_changed_source_and_compiler_task(tmp_path, message, expected):
    from evaluate import candidate_java_compile_failure
    path = 'src/main/java/Cache.java'
    error = RuntimeError(message.format(path=tmp_path / path, other=tmp_path / 'src/Other.java'))
    assert candidate_java_compile_failure(error, tmp_path, [path]) is expected
