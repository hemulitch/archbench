import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import opencode_runner  # noqa: E402
import run_agent  # noqa: E402


def test_native_adr_conditions_preserve_other_decisions(tmp_path):
    base = tmp_path / "upstream"
    case = tmp_path / "case"
    case.mkdir()
    (case / "issue.md").write_text("Task description", encoding="utf-8")
    target = Path("docs/architecture-decisions/target.md")
    neighbor = target.with_name("neighbor.md")
    (base / target.parent).mkdir(parents=True)
    (base / target).write_text("Target architectural rule", encoding="utf-8")
    (base / neighbor).write_text("Other decision", encoding="utf-8")

    for condition in run_agent.CONDITIONS:
        workspace = run_agent.make_workspace(base, condition, case / "adr", (target,))
        try:
            prompt = run_agent.render_prompt(case, condition, case / "adr", base=base, native_adrs=(target,))
            assert (workspace / target).is_file() == (condition != "no_adr")
            assert (workspace / neighbor).is_file()
            assert (f'<adr file="{target.as_posix()}">' in prompt) == (condition == "adr_in_prompt")
            assert ("Target architectural rule" in prompt) == (condition == "adr_in_prompt")
            assert "Other decision" not in prompt
        finally:
            shutil.rmtree(workspace.parent)


@pytest.mark.parametrize(("directory", "setting"), [
    ("docs/architecture-decisions", "native_adrs"),
    ("docs/adr", "target_adrs"),
])
def test_opencode_distinguishes_target_adr_from_neighbor(directory, setting):
    target = Path(directory) / "target.md"
    neighbor = target.with_name("neighbor.md")
    for file in (target, neighbor):
        events = [{
            "type": "tool_use",
            "part": {
                "tool": "read",
                "state": {
                    "status": "completed",
                    "output": "Architectural decision",
                    "input": {"filePath": f"/tmp/project/{file.as_posix()}"},
                },
            },
        }]
        assert opencode_runner.summarize(events, **{setting: (target,)})["read_adr"] == (file == target)


def test_case_context_preserves_neighbors_across_conditions(tmp_path):
    base = tmp_path / "upstream"
    case = tmp_path / "case"
    base.mkdir()
    (case / "adr").mkdir(parents=True)
    (case / "adr_context").mkdir()
    (case / "issue.md").write_text("Task description", encoding="utf-8")
    (case / "adr/target.md").write_text("Target architectural rule", encoding="utf-8")
    (case / "adr_context/neighbor.md").write_text("Other decision", encoding="utf-8")

    for condition in run_agent.CONDITIONS:
        workspace = run_agent.make_workspace(base, condition, case / "adr", context_adrs=case / "adr_context")
        try:
            prompt = run_agent.render_prompt(case, condition, case / "adr")
            assert (workspace / "docs/adr/target.md").is_file() == (condition != "no_adr")
            assert (workspace / "docs/adr/neighbor.md").is_file()
            assert ("Target architectural rule" in prompt) == (condition == "adr_in_prompt")
            assert "Other decision" not in prompt
        finally:
            shutil.rmtree(workspace.parent)


@pytest.mark.parametrize("harness", ["Claude Code", "OpenCode"])
@pytest.mark.parametrize(("read", "file", "success", "expected"), [
    (True, "docs/adr/target.md", True, True),
    (True, "docs/adr/target.md", False, False),
    (True, "docs/adr/neighbor.md", True, False),
    (False, "docs/adr/target.md", True, False),
    (True, "/other/project/docs/adr/target.md", True, False),
    (True, "docs/adr/target.md.bak", True, False),
])
def test_only_confirmed_target_reads_count(tmp_path, harness, read, file, success, expected):
    import json

    workspace = tmp_path / "project"
    file = str(workspace / file)
    if harness == "Claude Code":
        events = [
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read" if read else "Write", "id": "call-1",
                 "input": {"file_path": file}},
            ]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "call-1", "is_error": not success, "content": "result"},
            ]}},
        ]
        log = tmp_path / "transcript.jsonl"
        log.write_text("\n".join(json.dumps(event) for event in events))
        summarize, source = run_agent.summarize_transcript, log
    else:
        summarize = opencode_runner.summarize
        source = [{"type": "tool_use", "part": {
            "tool": "read" if read else "edit",
            "state": {"status": "completed" if success else "error", "output": "result", "input": {"filePath": file}},
        }}]
    assert summarize(source, target_adrs=(Path("docs/adr/target.md"),), workspace=workspace)["read_adr"] is expected


def test_report_groups_context_cases_and_counts_only_confirmed_read_metrics():
    from report import build

    config = {"agent": "opencode", "model_requested": "model", "condition": "adr_in_repo", "effort": "default",
              "repeat": 1, "task": "plain"}
    complete = {"outcome": "solved_clean", "functional": True}
    error = {"outcome": "evaluation_error", "functional": False}
    summary, markdown = build([
        {"config": config, "eval": complete, "agent": {"read_adr": True}},
        {"config": {**config, "task": "context", "adr_context": ["nearby.md"], "adr_read_metric_version": 2},
         "eval": error, "agent": {"read_adr": True}},
    ])
    by_task = {item["tasks"][0]: item["metrics"] for item in summary}
    assert by_task["plain"]["read_adr"] is None
    assert by_task["context"]["read_adr"] == 1
    assert by_task["context"]["evaluation_errors"] == 1
    assert by_task["context"]["M1_functional"] is None
    table = [line for line in markdown.splitlines() if line.startswith("|")]
    assert len({line.count("|") for line in table[:4]}) == 1


@pytest.mark.parametrize(("model", "context"), [
    ("qwen/qwen3-coder-next", 262_144),
    ("openai/gpt-6-luna", 1_050_000),
])
def test_pilot_openrouter_config_declares_model_without_registry(model, context):
    config = opencode_runner.run_config(f"openrouter/{model}")
    provider = config["provider"]["openrouter"]
    assert provider["npm"] == "@openrouter/ai-sdk-provider"
    assert provider["env"] == ["OPENROUTER_API_KEY"]
    assert provider["models"][model]["tool_call"] is True
    assert provider["models"][model]["limit"]["context"] == context
    assert config["permission"] == opencode_runner.CONFIG["permission"]


def test_gigachat_pilot_context():
    model = "GigaChat/GigaChat-4-708B-A41"
    config = opencode_runner.run_config(f"cloudru/{model}")
    assert config["provider"]["cloudru"]["models"][model]["limit"]["context"] == 1_000_000


def test_gigachat_uses_messages_protocol_only_for_target_model():
    gigachat = opencode_runner.run_config('cloudru/GigaChat/GigaChat-4-708B-A41')['provider']['cloudru']
    qwen = opencode_runner.run_config('cloudru/Qwen/Qwen3-Coder-Next')['provider']['cloudru']
    assert gigachat['npm'] == '@ai-sdk/anthropic'
    assert gigachat['env'] == ['CLOUDRU_API_KEY']
    assert gigachat['options']['baseURL'].endswith('/v1')
    assert qwen['npm'] == '@ai-sdk/openai-compatible'


def test_api_failure_not_mistaken_for_model_quality():
    from report import metrics
    config = {'repeat': 1}
    group = [
        {'config': config, 'agent': {'error': {'name': 'APIError'}}, 'eval': {'outcome': 'not_solved', 'functional': False}},
        {'config': config, 'agent': {'timed_out': True}, 'eval': {'outcome': 'solved_clean', 'functional': True}},
    ]
    m = metrics(group)
    assert m['api_errors'] == 1
    assert m['evaluated_runs'] == 1
    assert m['M1_functional'] == m['M2_clean'] == 1.0


@pytest.mark.parametrize('agent_exit', [False, True])
def test_agent_process_kills_child_on_timeout_and_normal_exit(tmp_path, agent_exit):
    import os
    import time
    child = tmp_path / 'child.log'
    child_code = f"import time; f=open({str(child)!r},'a');\nwhile True: f.write('x'); f.flush(); time.sleep(.025)"
    agent_code = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child_code!r}]); time.sleep(.2)"
    if not agent_exit:
        agent_code += '; time.sleep(20)'
    with (tmp_path/'transcript').open('wb') as out, (tmp_path/'stderr').open('wb') as err:
        code, timeout, interrupted = run_agent.run_agent_process([sys.executable,'-c',agent_code],
            prompt=b'',cwd=tmp_path,env=os.environ.copy(),transcript=out,stderr=err,timeout_s=.6)
    assert timeout is not agent_exit
    assert not interrupted
    assert code == (0 if agent_exit else None)
    assert child.exists()
    size=child.stat().st_size
    time.sleep(.2)
    assert child.stat().st_size == size


def test_interrupted_recovered_attempt_excluded_from_primary_metrics():
    from report import metrics
    m = metrics([{'config': {}, 'agent': {'interrupted': True}, 'eval': {'functional': True, 'outcome': 'solved_clean'}}])
    assert m['interrupted_runs'] == 1 and m['evaluated_runs'] == 0 and m['M2_clean'] is None
