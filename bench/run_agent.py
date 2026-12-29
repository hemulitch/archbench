"""Runs a coding agent on benchmark tasks and stores everything needed to recompute results.

    python bench/run_agent.py --tasks t1_acl_delivery --models claude-haiku-5-5 \
        --conditions adr_in_repo --repeats 1

Each run gets its own directory runs/<run_id>/:
    config.json        what was run: task, model, condition, prompt hash, versions, commit
    prompt.md          the exact prompt given to the agent
    transcript.jsonl   the agent's full event stream
    agent_stderr.log   anything the agent printed to stderr
    agent.json         summary of the agent session: turns, cost, tool calls, denials
    patch.diff         the agent's change against the base project
    eval.json          hidden tests + architecture check of patch.diff (bench/evaluate.py)

Metrics are computed from patch.diff only, so a run can be re-evaluated without
calling the model again: python bench/evaluate.py <task> runs/<id>/patch.diff

The agent sees a copy of the task source in a temporary directory outside the benchmark,
never hidden_tests/, arch/, solutions/ or task.yaml.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from urllib.parse import quote

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from adr_reads import record_read  # noqa: E402
import evaluate  # noqa: E402
import artifacts  # noqa: E402
import opencode_runner  # noqa: E402
from native import native_tool_versions, toolchain_env  # noqa: E402
from source import COPY_IGNORE, task_python, task_source  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "bench" / "prompts"
RUNS = ROOT / "runs"
VENV_BIN = ROOT / ".venv" / "bin"

# How the rules reach the agent.
CONDITIONS = {
    "no_adr": "target ADRs omitted from the workspace",
    "adr_in_repo": "target ADRs available in the workspace",
    "adr_in_prompt": "target ADRs available in the workspace and in the prompt",
}

# --- agent: Claude Code in headless mode ------------------------------------

CLAUDE_TOOLS = "Read,Edit,Write,Glob,Grep,Bash"
# Shell commands the agent may run without asking; anything else is denied.
CLAUDE_ALLOWED_BASH = [
    f"Bash({cmd}:*)"
    for cmd in (
        "python", "python3", "pytest", "ls", "cat", "head", "tail", "wc",
        "grep", "find", "sed", "diff", "git", "mkdir", "touch",
    )
]


def claude_command(model, effort, max_budget_usd):
    return [
        shutil.which("claude") or "claude",
        "-p",
        "--model", model,
        "--effort", effort,
        "--output-format", "stream-json",
        "--verbose",
        # Clean, reproducible agent: no personal settings, memory, plugins, MCP or skills.
        "--safe-mode",
        "--disable-slash-commands",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--tools", CLAUDE_TOOLS,
        # Edits inside the workspace are allowed, everything that would prompt is denied.
        "--permission-mode", "acceptEdits",
        "--permission-prompts", "none",
        "--max-budget-usd", str(max_budget_usd),
        "--allowedTools", *CLAUDE_ALLOWED_BASH,
    ]


def agent_env(venv_bin=VENV_BIN, task=None):
    parent = toolchain_env(task) if task is not None else os.environ
    private = {"ARCHBENCH_EXPECTED_TEST_COUNTS", "ARCHBENCH_NATIVE_TIMEOUT"}
    env = {k: v for k, v in parent.items() if not k.startswith("CLAUDE_CODE_") and k not in private}
    env["PATH"] = f"{venv_bin}{os.pathsep}{env.get('PATH', '')}"
    env["VIRTUAL_ENV"] = str(venv_bin.parent)
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def transcript_events(path):
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                yield event


def summarize_transcript(path, native_adrs=(), *, target_adrs=None, workspace=None):
    """Session facts that matter for analysis, taken from the stream-json log."""
    summary = {"tool_calls": {}, "read_adr": False, "read_diagram": False}
    pending_reads = {}
    for event in transcript_events(path):
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            summary["model"] = event.get("model")
            summary["claude_code_version"] = event.get("claude_code_version")
            summary["tools"] = event.get("tools")
        elif kind == "assistant":
            content = event.get("message", {}).get("content", [])
            for block in content if isinstance(content, list) else []:
                if block.get("type") != "tool_use":
                    continue
                name = block.get("name")
                summary["tool_calls"][name] = summary["tool_calls"].get(name, 0) + 1
                if name == "Read" and block.get("id"):
                    pending_reads[block["id"]] = block.get("input", {}).get("file_path")
        elif kind == "user":
            content = event.get("message", {}).get("content", [])
            for block in content if isinstance(content, list) else []:
                if block.get("type") != "tool_result":
                    continue
                file = pending_reads.pop(block.get("tool_use_id"), None)
                if not block.get("is_error") and block.get("content"):
                    record_read(summary, file, native_adrs, target_adrs, workspace)
        elif kind == "result":
            for key in ("subtype", "is_error", "num_turns", "duration_ms", "total_cost_usd",
                        "stop_reason", "terminal_reason", "usage", "permission_denials"):
                summary[key] = event.get(key)
            summary["final_message"] = event.get("result")
    summary.setdefault("subtype", "no_result_event")
    return summary


# --- workspace ----------------------------------------------------------------

def git(workspace, *args, **kwargs):
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "archbench", "GIT_AUTHOR_EMAIL": "archbench@localhost",
        "GIT_COMMITTER_NAME": "archbench", "GIT_COMMITTER_EMAIL": "archbench@localhost",
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    }
    return subprocess.run(["git", *args], cwd=workspace, env=env, check=True,
                          capture_output=True, text=True, **kwargs)


def make_workspace(base, condition, case_adrs=None, native_adrs=(), *, context_adrs=None):
    workspace = Path(tempfile.mkdtemp(prefix="archbench-ws-")) / "project"
    shutil.copytree(base, workspace, symlinks=True, ignore=COPY_IGNORE)
    if native_adrs and condition == "no_adr":
        for adr in native_adrs:
            (workspace / adr).unlink()
    if case_adrs is not None:
        if condition != "no_adr" and case_adrs.is_dir():
            populate_adrs(case_adrs, workspace / "docs" / "adr")
    elif condition == "no_adr" and not native_adrs:
        shutil.rmtree(workspace / "docs" / "adr", ignore_errors=True)
        if not any((workspace / "docs").iterdir()):
            (workspace / "docs").rmdir()
        readme = workspace / "README.md"
        lines = readme.read_text(encoding="utf-8").splitlines(keepends=True)
        readme.write_text("".join(l for l in lines if "docs/adr" not in l), encoding="utf-8")
    if context_adrs is not None:
        populate_adrs(context_adrs, workspace / "docs" / "adr")
    git(workspace, "init", "-q", "-b", "main")
    # Ignore build noise without adding a visible .gitignore to the project.
    (workspace / ".git" / "info" / "exclude").write_text(
        "__pycache__/\n*.pyc\n.pytest_cache/\n", encoding="utf-8")
    git(workspace, "add", "-A")
    git(workspace, "commit", "-q", "-m", "base")
    return workspace


def populate_adrs(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for path in source.glob("*.md"):
        with (destination / path.name).open("xb") as file:
            file.write(path.read_bytes())


def agent_patch(workspace):
    git(workspace, "add", "-A")
    return git(workspace, "diff", "--cached", "--binary", "HEAD").stdout


def render_prompt(task_dir, condition, adr_dir, *, base=None, native_adrs=()):
    issue = (task_dir / "issue.md").read_text(encoding="utf-8").strip()
    rules = ""
    if condition == "adr_in_prompt":
        files = [(f"docs/adr/{path.name}", path) for path in sorted(adr_dir.glob("*.md"))]
        files.extend((adr.as_posix(), base / adr) for adr in native_adrs)
        adrs = "\n\n".join(
            f'<adr file="{label}">\n{path.read_text(encoding="utf-8").strip()}\n</adr>'
            for label, path in files
        )
        rules = (PROMPTS / "rules.md").read_text(encoding="utf-8").replace("{adrs}", adrs)
    template = (PROMPTS / "task.md").read_text(encoding="utf-8")
    return template.replace("{rules}", rules).replace("{issue}", issue)


# --- provenance -------------------------------------------------------------

def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def tree_hash(directory):
    directory = Path(directory)
    paths = []
    for root, dirs, names in os.walk(directory):
        relative = Path(root).relative_to(directory)
        dirs[:] = [name for name in dirs
                   if name not in {"node_modules", "__pycache__", ".pytest_cache", ".venv", ".gocache"}
                   and (relative / name).as_posix() not in {"test/deps", "test/target"}]
        paths.extend(Path(root) / name for name in names if name != ".DS_Store")
    digest = hashlib.sha256()
    for path in sorted(paths):
        if path.is_file():
            digest.update(str(path.relative_to(directory)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def bench_commit():
    def out(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    commit = out("rev-parse", "HEAD")
    if commit:
        return {"commit": commit, "dirty": bool(out("status", "--porcelain"))}
    return {"commit": os.environ.get("ARCHBENCH_COMMIT", "unknown"),
            "dirty": os.environ.get("ARCHBENCH_DIRTY", "true") != "false"}


def tool_versions(harness, opencode_version, venv_bin=VENV_BIN):
    def out(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return None
    aact = json.loads((ROOT / "node_modules" / "aact" / "package.json").read_text())["version"]
    versions = {
        "python_agent_env": out([str(venv_bin / "python"), "--version"]),
        "aact": aact,
    }
    if harness == "claude-code":
        versions["claude_code"] = out([shutil.which("claude") or "claude", "--version"])
    else:
        versions["opencode"] = opencode_version
    return versions


# --- one run -----------------------------------------------------------------

def execution_status(agent):
    if agent.get("interrupted"):
        return "interrupted"
    if agent.get("timed_out"):
        return "timeout"
    if agent.get("subtype") in {"error_max_budget_usd", "error_max_turns"}:
        return "limit_reached"
    if agent.get("subtype") == "no_result_event":
        return "infrastructure_error"
    if agent.get("exit_code") == 0 and not agent.get("is_error") and not agent.get("error"):
        return "completed"
    return "infrastructure_error"


def run_id(task_id, agent, model, condition, effort, repeat):
    if agent == "opencode":
        model = quote(model, safe="").replace("_", "%5F")
        effort = quote(effort, safe="").replace("_", "%5F")
    return f"{task_id}__{agent}__{model}__{condition}__{effort}__r{repeat}"


def run_agent_process(command, *, prompt, cwd, env, transcript, stderr, timeout_s):
    """Stop the entire agent process group before reading logs or taking a patch."""
    def interrupted_signal(_signum, _frame):
        raise KeyboardInterrupt

    previous_term = signal.signal(signal.SIGTERM, interrupted_signal)
    process = None
    try:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                   stdout=transcript, stderr=stderr, start_new_session=True)
        try:
            process.communicate(input=prompt, timeout=timeout_s)
            return process.returncode, False, False
        except subprocess.TimeoutExpired:
            return None, True, False
        except KeyboardInterrupt:
            return None, False, True
    finally:
        try:
            if process is not None:
                # Also kill group members if the CLI has already returned. A
                # background server may still have the transcript file open.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        finally:
            signal.signal(signal.SIGTERM, previous_term)


def run_one(task_id, model, condition, effort, repeat, timeout_s, max_budget_usd, keep_workspace,
            *, harness="claude-code", opencode_binary=None, opencode_version=None, series=None):
    rid = run_id(task_id, harness, model, condition, effort, repeat)
    if Path(rid).name != rid or chr(92) in rid:
        raise ValueError("invalid run identifier")
    if series is not None:
        cell = artifacts.series_dir(RUNS, series) / rid
        with artifacts.lock(cell):
            return _run_one(task_id, model, condition, effort, repeat, timeout_s, max_budget_usd,
                            keep_workspace, harness=harness, opencode_binary=opencode_binary,
                            opencode_version=opencode_version, series=series, cell=cell)
    return _run_one(task_id, model, condition, effort, repeat, timeout_s, max_budget_usd,
                    keep_workspace, harness=harness, opencode_binary=opencode_binary,
                    opencode_version=opencode_version, series=None, cell=None)


def _run_one(task_id, model, condition, effort, repeat, timeout_s, max_budget_usd, keep_workspace,
             *, harness, opencode_binary, opencode_version, series, cell):
    task_dir = ROOT / "tasks" / task_id
    rid = run_id(task_id, harness, model, condition, effort, repeat)
    out = RUNS / rid
    if series is None and (out / "eval.json").exists():
        print(f"skip  {rid} (done)")
        return json.loads((out / "eval.json").read_text(encoding="utf-8"))
    if series is None and out.exists():
        raise RuntimeError(f"Unfinished attempt preserved at {out}; recover its patch or explicitly archive before retrying")
    if series is None:
        out.mkdir(parents=True)

    task = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    base = task_source(task_dir, task)
    case_adrs = task_dir / "adr" if "source" in task else None
    context_adrs = task_dir / "adr_context"
    native_adrs = tuple(Path(adr) for adr in task.get("adr_paths", []))
    for adr in native_adrs:
        path = (base / adr).resolve()
        if adr.is_absolute() or ".." in adr.parts or not path.is_relative_to(base.resolve()) or not path.is_file():
            raise ValueError(f"{task_id}: invalid native ADR path {adr}")
    stdin_prompt = render_prompt(task_dir, condition, case_adrs or base / "docs" / "adr",
                                 base=base, native_adrs=native_adrs)
    venv_bin = task_python(task).parent
    prompt = stdin_prompt
    if harness == "opencode":
        # OpenCode v1 prepends a newline when appending stdin to the empty CLI message.
        prompt = "\n" + stdin_prompt
        command = opencode_runner.command(opencode_binary, model, effort if effort != "default" else None)
    else:
        command = claude_command(model, effort, max_budget_usd)
    config = {
        "run_id": rid,
        "task": task_id,
        "task_hash": tree_hash(task_dir),
        "agent": harness,
        "model_requested": model,
        "effort": effort,
        "condition": condition,
        "condition_description": CONDITIONS[condition],
        "repeat": repeat,
        "prompt_sha256": sha256_text(prompt),
        "command": command,
        "timeout_s": timeout_s,
        "max_budget_usd": max_budget_usd,
        "bench": bench_commit(),
        "versions": tool_versions(harness, opencode_version, venv_bin),
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    if harness == "opencode":
        config["provider"] = model.split("/", 1)[0]
        config["harness_config"] = opencode_runner.run_config(model)
    if "native_tool" in task:
        config["native_tools"] = native_tool_versions(task, base)
    if "source" in task:
        config["task_source"] = task["source"]
    if native_adrs:
        config["adr_paths"] = [adr.as_posix() for adr in native_adrs]
    target_adrs = native_adrs + tuple(
        Path("docs/adr") / path.name
        for path in sorted((case_adrs or base / "docs" / "adr").glob("*.md"))
    )
    config["adr_context"] = sorted(path.name for path in context_adrs.glob("*.md"))
    if "case_design" in task:
        config["case_design"] = task["case_design"]
    config["adr_read_metric_version"] = 2
    if series is not None:
        config.update(series_id=series, planned_run_id=rid, bench_hash=tree_hash(ROOT / "bench"),
                      provenance=artifacts.provenance(ROOT, task_dir, artifacts.source_hash(base), tree_hash),
                      evaluation_environment=artifacts.evaluation_environment(task_python(task)))
        fingerprint = artifacts.digest({**{k: v for k, v in config.items() if k not in {"started_at", "bench"}},
                                        "bench": config["bench"]["commit"]})
        out, saved = artifacts.prepare_attempt(cell, fingerprint)
        if saved:
            print(f"skip  {out.relative_to(RUNS)} ({artifacts.status(out)['status']})")
            evaluation = out / "eval.json"
            return json.loads(evaluation.read_text()) if evaluation.exists() else None
        config.update(run_id=str(out.relative_to(RUNS)), fingerprint=fingerprint,
                      attempt_id=out.name)
        artifacts.write_json(out / "status.json", {"status": "running", "at": artifacts.now()})
    (out / "prompt.md").write_text(prompt, encoding="utf-8")
    artifacts.write_json(out / "config.json", config)
    try:
        return execute_attempt(task_dir, task, base, condition, case_adrs, native_adrs, context_adrs,
                               target_adrs, venv_bin, stdin_prompt, command, config, out, timeout_s,
                               keep_workspace, harness)
    except Exception:
        if series is None:
            raise
        stage = artifacts.status(out)["status"]
        (out / "failure.log").write_text(traceback.format_exc(), encoding="utf-8")
        if stage != "evaluated":
            recoverable = stage == "evaluating" or (out / "patch.diff").exists()
            failure_state = ("evaluation_error" if recoverable else "interrupted" if
                             (out / "workspace.json").exists() else "infrastructure_error")
            artifacts.write_json(out / "status.json", {"status": failure_state, "stage": stage, "at": artifacts.now()})
        print(f"      {stage} failed; artifacts {out}", flush=True)
        return None


def execute_attempt(task_dir, task, base, condition, case_adrs, native_adrs, context_adrs, target_adrs,
                    venv_bin, stdin_prompt, command, config, out, timeout_s, keep_workspace, harness):
    series = config.get("series_id")
    rid = config["run_id"]
    workspace = make_workspace(base, condition, case_adrs, native_adrs,
                               context_adrs=context_adrs if context_adrs.is_dir() else None)
    if series is not None:
        artifacts.write_json(out / "workspace.json", {"path": str(workspace)})
    env = agent_env(venv_bin, task)
    if "python_path" in task:
        paths = [str(workspace / task["python_path"])]
        if env.get("PYTHONPATH"):
            paths.append(env["PYTHONPATH"])
        env["PYTHONPATH"] = os.pathsep.join(paths)
    if harness == "opencode":
        env = opencode_runner.environment(env, workspace.parent / "opencode-state",
                                          config["harness_config"])
    print(f"run   {rid}\n      workspace {workspace}", flush=True)
    started = time.monotonic()
    with open(out / "transcript.jsonl", "wb") as transcript, open(out / "agent_stderr.log", "wb") as stderr:
        exit_code, timed_out, interrupted = run_agent_process(
            command, prompt=stdin_prompt.encode("utf-8"), cwd=workspace, env=env,
            transcript=transcript, stderr=stderr, timeout_s=timeout_s)

    transcript_path = out / "transcript.jsonl"
    if harness == "opencode":
        agent = opencode_runner.summarize(transcript_events(transcript_path), native_adrs,
                                          target_adrs=target_adrs, workspace=workspace)
        if config["provider"] == "cloudru":
            # The custom provider has no USD tariff metadata in OpenCode.
            agent["total_cost_usd"] = None
    else:
        agent = summarize_transcript(transcript_path, native_adrs, target_adrs=target_adrs, workspace=workspace)
    agent.update(exit_code=exit_code, timed_out=timed_out, interrupted=interrupted,
                 wall_time_s=round(time.monotonic() - started, 1))
    (out / "agent.json").write_text(json.dumps(agent, ensure_ascii=False, indent=2), encoding="utf-8")

    patch = agent_patch(workspace)
    (out / "patch.diff").write_text(patch, encoding="utf-8")
    if series is not None:
        artifacts.write_json(out / "patch.json", {"sha256": sha256_text(patch)})
    if keep_workspace:
        print(f"      kept workspace {workspace}")
    else:
        shutil.rmtree(workspace.parent, ignore_errors=True)

    if interrupted:
        if series is not None:
            artifacts.write_json(out / "status.json", {"status": "interrupted", "at": artifacts.now()})
        print(f"Interrupted: saved patch for offline evaluation at {out}", flush=True)
        raise KeyboardInterrupt

    state = execution_status(agent)
    if series is not None:
        artifacts.write_json(out / "status.json", {"status": "evaluating", "at": artifacts.now()})
    if series is not None and state == "infrastructure_error":
        result = {"functional": False, "outcome": "infrastructure_error"}
    else:
        result = evaluate.evaluate(task_dir, patch)
    result["agent_ok"] = state == "completed"
    if series is not None:
        result["execution_status"] = state
        result = artifacts.save_evaluation(out, result, {**config["provenance"],
                            "patch_sha256": sha256_text(patch), "versions": config["versions"],
                            "native_tools": config.get("native_tools", {}),
                            "environment": config["evaluation_environment"]})
        if result["outcome"] == "evaluation_error":
            artifacts.write_json(out / "status.json", {"status": "evaluation_error", "stage": "evaluating",
                                                       "at": artifacts.now()})
            return None
        artifacts.write_json(out / "eval.json", result)
        artifacts.write_json(out / "status.json", {"status": "infrastructure_error" if state == "infrastructure_error"
                                                   else "evaluated", "execution_status": state, "at": artifacts.now()})
    else:
        artifacts.write_json(out / "eval.json", result)
    progress = f"steps {agent['steps']}" if harness == "opencode" else f"turns {agent.get('num_turns')}"
    cost = agent.get("total_cost_usd")
    cost_label = f"${cost:.3f}" if cost is not None else "—"
    print(f"      {result['outcome']}  tests {result.get('existing_passed')} + {result.get('feature_passed')}"
          f"  rules {result.get('violated_rules')}  {progress}"
          f"  cost {cost_label}  read_adr {agent['read_adr']}"
          f"  {agent['wall_time_s']}s", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", default="all", help="comma-separated task ids or 'all'")
    parser.add_argument("--agent", choices=["claude-code", "opencode"], default="claude-code")
    parser.add_argument("--models", help="comma-separated model ids (provider/model for OpenCode)")
    parser.add_argument("--conditions", default="adr_in_repo", help=f"comma-separated: {', '.join(CONDITIONS)}")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], help="Claude Code only")
    parser.add_argument("--variant", help="provider-specific OpenCode model variant")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=1800, help="seconds per run")
    parser.add_argument("--max-budget-usd", type=float, help="per run (Claude Code only)")
    parser.add_argument("--keep-workspace", action="store_true")
    parser.add_argument("--series", help="explicit immutable series ID; omit to resume legacy flat runs")
    args = parser.parse_args()
    if args.repeats < 1 or args.timeout < 1:
        parser.error("--repeats and --timeout must be positive")

    all_tasks = sorted(p.name for p in (ROOT / "tasks").iterdir() if (p / "task.yaml").exists())
    tasks = all_tasks if args.tasks == "all" else args.tasks.split(",")
    conditions = args.conditions.split(",")
    for name in tasks:
        if name not in all_tasks:
            parser.error(f"unknown task {name}")
    for name in conditions:
        if name not in CONDITIONS:
            parser.error(f"unknown condition {name}")

    opencode_binary = opencode_version = None
    if args.agent == "opencode":
        if args.effort is not None or args.max_budget_usd is not None:
            parser.error("--effort and --max-budget-usd are supported only by Claude Code")
        models = [model.strip() for model in (args.models or "").split(",")]
        if any(not model.partition("/")[0] or not model.partition("/")[2] for model in models):
            parser.error("OpenCode requires --models with provider/model IDs")
        if any(model.startswith("cloudru/") for model in models):
            if not os.environ.get(opencode_runner.CLOUDRU_API_KEY, "").strip():
                parser.error(f"set {opencode_runner.CLOUDRU_API_KEY} in the environment for Cloud.ru models")
        if args.variant in ("", "default"):
            parser.error("omit --variant to use the provider default")
        effort = args.variant or "default"
        budget = None
        opencode_binary = shutil.which("opencode")
        if not opencode_binary:
            parser.error(f"OpenCode {opencode_runner.VERSION} was not found on PATH")
        try:
            with tempfile.TemporaryDirectory(prefix="archbench-opencode-") as tmp:
                version = subprocess.run(
                    [opencode_binary, "--version"], cwd=tmp,
                    env=opencode_runner.environment(agent_env(), Path(tmp)),
                    capture_output=True, text=True, timeout=10, check=True,
                )
        except (OSError, subprocess.SubprocessError) as error:
            parser.error(f"could not get OpenCode version: {error}")
        opencode_version = version.stdout.strip()
        if opencode_version != opencode_runner.VERSION:
            parser.error(f"expected OpenCode {opencode_runner.VERSION}, got {opencode_version!r}")
    else:
        if args.variant is not None:
            parser.error("--variant is supported only by OpenCode")
        models = (args.models or "claude-haiku-5-5").split(",")
        effort = args.effort or "high"
        budget = args.max_budget_usd if args.max_budget_usd is not None else 5.0

    if args.series is not None:
        settings = {"tasks": {name: tree_hash(ROOT / "tasks" / name) for name in tasks},
                    "models": models, "conditions": conditions, "repeats": args.repeats,
                    "agent": args.agent, "effort": effort, "timeout_s": args.timeout,
                    "max_budget_usd": budget, "bench_hash": tree_hash(ROOT / "bench"),
                    "dependencies": {name: sha256_text((ROOT / name).read_text())
                                     for name in ("requirements.lock", "package-lock.json")}}
        planned = [run_id(t, args.agent, m, c, effort, r) for r in range(1, args.repeats + 1)
                   for m in models for c in conditions for t in tasks]
        if len(set(planned)) != len(planned):
            parser.error("tasks, models and conditions must not contain duplicates")
        try:
            artifacts.freeze_manifest(artifacts.series_dir(RUNS, args.series), settings, planned)
        except ValueError as error:
            parser.error(str(error))

    failed = False
    for repeat in range(1, args.repeats + 1):
        for model in models:
            for condition in conditions:
                for task_id in tasks:
                    for _ in range(2 if args.series is not None else 1):
                        result = run_one(task_id, model, condition, effort, repeat,
                                         args.timeout, budget, args.keep_workspace, harness=args.agent,
                                         opencode_binary=opencode_binary, opencode_version=opencode_version,
                                         series=args.series)
                        if args.series is None:
                            break
                        if result is None:
                            failed = True
                            break
                        if result.get("execution_status") == "interrupted":
                            failed = True
                            break
                        if result.get("execution_status") != "infrastructure_error":
                            break
                    else:
                        failed = True
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
