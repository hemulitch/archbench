import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import artifacts
import report
import run_agent
import validate


@pytest.fixture
def local_agent(tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    monkeypatch.setattr(run_agent, "RUNS", runs)
    monkeypatch.setattr(report, "RUNS", runs)
    monkeypatch.setattr(run_agent, "tool_versions", lambda *args: {"opencode": "test-local"})
    mode = tmp_path / "mode"
    mode.write_text("correct")
    invocations = tmp_path / "invocations"
    fake = tmp_path / "fake-opencode"
    case = run_agent.ROOT / "tasks/t6_rolling_catalog/solutions"
    fake.write_text(f'''#!{sys.executable}
import json, pathlib, subprocess, sys, time
if "--version" in sys.argv:
    print("1.2.27")
    sys.exit(0)
sys.stdin.read()
with open({str(invocations)!r}, "a") as stream:
    stream.write("called\\n")
mode = pathlib.Path({str(mode)!r}).read_text()
if mode == "api_error":
    print(json.dumps({{"type": "error", "error": {{"name": "APIError", "data": {{"statusCode": 503}}}}}}))
    sys.exit(1)
variant = "violating" if mode == "violating" else "correct"
subprocess.run(["git", "apply", str(pathlib.Path({str(case)!r}) / (variant + ".patch"))], check=True)
if mode == "timeout":
    time.sleep(30)
print(json.dumps({{"type": "step_finish", "part": {{"reason": "stop", "tokens": {{"input": 1, "output": 1}}}}}}))
''')
    fake.chmod(0o755)

    def run(**kwargs):
        return run_agent.run_one("t6_rolling_catalog", "local/fake", "adr_in_repo", "default", 1,
                                 kwargs.pop("timeout", 5), None, False, harness="opencode",
                                 opencode_binary=str(fake), opencode_version="test-local", **kwargs)

    return run, runs, mode, invocations


def test_end_to_end_resume_and_append_only_reevaluation(local_agent):
    run, runs, mode, invocations = local_agent
    result = run()
    assert result["outcome"] == "solved_clean"
    assert run()["outcome"] == "solved_clean"
    assert invocations.read_text().splitlines() == ["called"]
    directory = next(runs.rglob("eval.json")).parent
    original = (directory / "eval.json").read_bytes()
    reevaluated = report.load_runs(True, "default")
    assert reevaluated[0]["eval"]["outcome"] == "solved_clean"
    assert (directory / "eval.json").read_bytes() == original
    assert len(list((directory / "evaluations").glob("*.json"))) == 2
    assert invocations.read_text().splitlines() == ["called"]
    with pytest.raises(ValueError, match="configuration changed"):
        run(timeout=10)


def test_infrastructure_retry_preserves_both_attempts(local_agent):
    run, runs, mode, invocations = local_agent
    mode.write_text("api_error")
    assert run()["execution_status"] == "infrastructure_error"
    first = next(runs.rglob("eval.json"))
    original = first.read_bytes()
    mode.write_text("violating")
    assert run()["outcome"] == "solved_violation"
    assert first.read_bytes() == original
    selected = report.load_runs(False, "default")
    assert len(selected) == 1
    assert selected[0]["attempts"] == 2
    assert selected[0]["eval"]["outcome"] == "solved_violation"
    assert report.metrics(selected)["runs"] == 1
    assert len(invocations.read_text().splitlines()) == 2


def test_retry_limit_does_not_launch_a_third_attempt(local_agent):
    run, runs, mode, invocations = local_agent
    mode.write_text("api_error")
    for _ in range(3):
        run()
    assert len(invocations.read_text().splitlines()) == 2
    metrics = report.metrics(report.load_runs(False, "default"))
    assert metrics["runs"] == 0
    assert metrics["M1_functional"] is None
    assert metrics["infrastructure_errors"] == 1
    assert metrics["attempts"] == 2


def test_timeout_patch_is_evaluated_and_not_retried(local_agent):
    run, runs, mode, invocations = local_agent
    mode.write_text("timeout")
    result = run(timeout=1)
    assert result["execution_status"] == "timeout"
    assert result["outcome"] == "solved_clean"
    assert not result["agent_ok"]
    assert run(timeout=1)["outcome"] == "solved_clean"
    assert len(invocations.read_text().splitlines()) == 1
    assert report.metrics(report.load_runs(False))["runs"] == 1


def test_reevaluation_rejects_modified_patch(local_agent):
    run, runs, _, _ = local_agent
    run()
    patch = next(runs.rglob("patch.diff"))
    patch.write_text(patch.read_text() + "\n")
    with pytest.raises(ValueError, match="patch changed"):
        report.load_runs(True)


def test_evaluator_failure_can_be_recovered_without_agent_call(local_agent, monkeypatch):
    run, runs, _, invocations = local_agent
    evaluate = run_agent.evaluate.evaluate

    def broken_evaluator(*args):
        raise RuntimeError("local evaluator failure")

    monkeypatch.setattr(run_agent.evaluate, "evaluate", broken_evaluator)
    assert run() is None
    assert len(list(runs.rglob("patch.diff"))) == 1
    assert not list(runs.rglob("eval.json"))
    monkeypatch.setattr(run_agent.evaluate, "evaluate", evaluate)
    recovered = report.load_runs(True)
    assert recovered[0]["eval"]["outcome"] == "solved_clean"
    assert run()["outcome"] == "solved_clean"
    assert len(invocations.read_text().splitlines()) == 1


def test_changed_environment_cannot_resume_or_reevaluate(local_agent, monkeypatch):
    run, _, _, _ = local_agent
    run()
    monkeypatch.setattr(artifacts, "evaluation_environment", lambda *args: {"python": "changed"})
    with pytest.raises(ValueError, match="configuration changed"):
        run()
    with pytest.raises(ValueError, match="environment changed"):
        report.load_runs(True)


def test_cli_runs_frozen_series_and_writes_coverage(local_agent, monkeypatch, tmp_path):
    _, runs, _, _ = local_agent
    fake = tmp_path / "fake-opencode"
    which = run_agent.shutil.which
    monkeypatch.setattr(run_agent.shutil, "which", lambda name: str(fake) if name == "opencode" else which(name))
    monkeypatch.setattr(sys, "argv", ["run_agent", "--agent", "opencode", "--models", "local/fake",
                                     "--tasks", "t6_rolling_catalog", "--timeout", "5", "--series", "cli"])
    run_agent.main()
    assert (runs / "cli/manifest.json").exists()
    monkeypatch.setattr(report, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(sys, "argv", ["report", "--series", "cli"])
    report.main()
    matrix = json.loads((tmp_path / "reports/cli/coverage.json").read_text())
    assert matrix["planned"] == matrix["observed"] == 1
    assert matrix["missing"] == []


def test_reevaluation_guards_case_and_checker_versions(local_agent, monkeypatch):
    run, _, _, _ = local_agent
    run()
    real = artifacts.provenance

    def changed_checker(*args):
        return {**real(*args), "checker_hash": "different"}

    monkeypatch.setattr(artifacts, "provenance", changed_checker)
    with pytest.raises(ValueError, match="checker changed"):
        report.load_runs(True)
    assert report.load_runs(True, allow_checker_change=True)[0]["eval"]["outcome"] == "solved_clean"

    def changed_case(*args):
        return {**real(*args), "task_hash": "different"}

    monkeypatch.setattr(artifacts, "provenance", changed_case)
    with pytest.raises(ValueError, match="task_hash changed"):
        report.load_runs(True, allow_checker_change=True)


def test_manifest_is_immutable_and_reports_missing_cells(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "RUNS", tmp_path)
    directory = artifacts.series_dir(tmp_path, "pilot")
    artifacts.freeze_manifest(directory, {"timeout": 300}, ["a", "b"])
    artifacts.freeze_manifest(directory, {"timeout": 300}, ["a", "b"])
    with pytest.raises(ValueError, match="configuration changed"):
        artifacts.freeze_manifest(directory, {"timeout": 600}, ["a", "b"])
    run = {"config": {"planned_run_id": "a"}, "eval": {"execution_status": "completed"}, "attempts": 2}
    assert report.coverage([run], "pilot") == {
        "series": "pilot", "planned": 2, "observed": 1, "missing": ["b"],
        "unexpected": [], "infrastructure_errors": [], "attempts": 2,
    }


def test_interrupted_attempt_is_kept_and_lock_excludes_concurrent_run(tmp_path):
    with artifacts.lock(tmp_path):
        with pytest.raises(RuntimeError, match="another process"):
            with artifacts.lock(tmp_path):
                pass
        first, _ = artifacts.prepare_attempt(tmp_path, "signature")
        artifacts.write_json(first / "config.json", {"fingerprint": "signature"})
        artifacts.write_json(first / "status.json", {"status": "running"})
        second, _ = artifacts.prepare_attempt(tmp_path, "signature")
        assert first != second
        assert artifacts.status(first)["status"] == "interrupted"


def test_legacy_evaluation_is_readable_but_not_silently_reevaluated(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "RUNS", tmp_path)
    directory = tmp_path / "legacy-run"
    artifacts.write_json(directory / "config.json", {"run_id": "old", "task": "t6_rolling_catalog"})
    artifacts.write_json(directory / "eval.json", {"functional": True, "outcome": "solved_clean"})
    assert report.load_runs(False)[0]["eval"]["outcome"] == "solved_clean"
    with pytest.raises(ValueError, match="legacy run"):
        report.load_runs(True)


@pytest.mark.parametrize("case", ["../escape", "", "x/y", ".hidden"])
def test_series_name_cannot_escape_runs(tmp_path, case):
    with pytest.raises(ValueError):
        artifacts.series_dir(tmp_path, case)


@pytest.mark.parametrize("allowed", [False, True])
def test_skipped_test_is_not_a_pass_without_explicit_allowance(tmp_path, allowed):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_existing.py").write_text(
        'import pytest\n@pytest.mark.skip(reason="probe")\ndef test_required(): assert False\n')
    task = {"allowed_test_skips": ["test_existing::test_required"]} if allowed else {}
    results = validate.run_pytest(tmp_path, tmp_path, task, tmp_path)
    assert results == {"test_existing::test_required": allowed}


def test_pytest_collection_error_is_not_an_evaluated_solution(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_existing.py").write_text("def broken(:\n")
    with pytest.raises(RuntimeError, match="pytest failed"):
        validate.run_pytest(tmp_path, tmp_path, {}, tmp_path)


def test_report_uses_total_share_when_repeats_are_incomplete():
    def item(repeat, outcome):
        return {"config": {"agent": "local", "model_requested": "fake", "condition": "no_adr",
                           "effort": "default", "repeat": repeat, "task": "t6"},
                "eval": {"functional": outcome == "solved_clean", "outcome": outcome}, "agent": {}}
    summary, markdown = report.build([item(1, "solved_clean"), item(1, "not_solved"), item(2, "solved_clean")])
    assert summary[0]["metrics"]["M1_functional"] == 2 / 3
    assert "67% (50%–100%)" in markdown


@pytest.mark.parametrize("subtype", ["error_max_budget_usd", "error_max_turns"])
def test_agent_resource_limit_is_not_an_infrastructure_error(subtype):
    assert run_agent.execution_status({"exit_code": 1, "is_error": True, "subtype": subtype}) == "limit_reached"


def test_missing_claude_result_is_an_infrastructure_error():
    assert run_agent.execution_status({"exit_code": 0, "subtype": "no_result_event"}) == "infrastructure_error"
