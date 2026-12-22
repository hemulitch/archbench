import shutil
import sys
from pathlib import Path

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


def test_opencode_distinguishes_target_adr_from_neighbor():
    target = Path("docs/architecture-decisions/target.md")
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
        assert opencode_runner.summarize(events, (target,))["read_adr"] == (file == target)
