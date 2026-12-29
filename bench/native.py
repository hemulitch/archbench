"""Shared execution and result checks for benchmark-owned native test probes."""
import json
import os
import platform
import shutil
import signal
import subprocess
from collections import Counter
from pathlib import Path


NATIVE_TIMEOUT = 540
SUPERVISOR_MARGIN = 60
BENCH = Path(__file__).resolve().parent


class TestRunError(RuntimeError):
    """The selected tests did not produce a complete, usable result."""


def toolchain_env(task):
    env = dict(os.environ)
    if task.get("native_tool") in {"maven", "gradle"}:
        version = str(task.get("native_java_version", "21"))
        if "native_java_version" in task:
            env.setdefault("JAVA_VERSION", version)
        home = env.get(f"ARCHBENCH_JAVA_{version}_HOME")
        if home:
            env["JAVA_HOME"] = home
            env["PATH"] = str(Path(home) / "bin") + os.pathsep + env.get("PATH", "")
    if task.get("native_tool") == "dotnet" and "native_dotnet_version" in task:
        home = env.get(f"ARCHBENCH_DOTNET_{task['native_dotnet_version']}_ROOT")
        if home:
            env["DOTNET_ROOT"] = home
            env["PATH"] = home + os.pathsep + env.get("PATH", "")
    return env


def runner_env(task):
    return {
        **toolchain_env(task),
        "ARCHBENCH_NATIVE_TIMEOUT": str(task.get("native_timeout_seconds", NATIVE_TIMEOUT)),
        "ARCHBENCH_EXPECTED_TEST_COUNTS": json.dumps(task.get("native_test_counts", {})),
    }


def runner_timeout(task, override=None, fallback=600):
    if "native_tool" in task:
        minimum = task.get("native_timeout_seconds", NATIVE_TIMEOUT) + SUPERVISOR_MARGIN
        return max(minimum, override or 0)
    return fallback if override is None else override


def run_check(command, *, cwd, timeout, env=None):
    with subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        finally:
            if process.returncode != 0:
                # Include children left behind by a timed-out compiler or test host.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def detail(completed):
    return "\n".join((completed.stdout + "\n" + completed.stderr).strip().splitlines()[-30:])


def executable(name, workspace):
    search = os.pathsep.join(
        entry for entry in os.get_exec_path()
        if Path(entry).is_absolute() and not Path(entry).resolve().is_relative_to(workspace.resolve())
    )
    found = shutil.which(name, path=search) if search or os.path.isabs(name) else None
    if not found or not Path(found).is_absolute() or Path(found).resolve().is_relative_to(workspace.resolve()):
        raise TestRunError(f"tool unavailable outside the candidate workspace: {name}")
    return found


def gradle_launcher(workspace):
    override = os.environ.get("ARCHBENCH_GRADLE")
    return executable(override, workspace) if override else str(workspace / "gradlew")


def run_native(command, workspace, timeout=None, env=None):
    timeout = int(os.environ.get("ARCHBENCH_NATIVE_TIMEOUT", NATIVE_TIMEOUT)) if timeout is None else timeout
    try:
        return subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired as error:
        output = [part.decode(errors="replace") if isinstance(part, bytes) else part or ""
                  for part in (error.stdout, error.stderr)]
        captured = subprocess.CompletedProcess(command, None, *output)
        raise TestRunError(f"{error}\n{detail(captured)}".rstrip()) from error
    except OSError as error:
        raise TestRunError(str(error)) from error


def results_of(runner, expected, records, completed):
    counts = Counter(selector for selector, _, _ in records)
    problems = [f"missing {name}: ran {counts[name]}/{count}" for name, count in expected.items()
                if counts[name] < count]
    problems += [f"unexpected count for {name}: ran {counts[name]}/{expected.get(name, 0)}"
                 for name in counts if counts[name] > expected.get(name, 0)]
    results = {}
    for _, name, status in records:
        if status in {"skip", "error"}:
            problems.append(f"{status}: {name}")
        if name in results:
            problems.append(f"duplicate result: {name}")
        results[name] = status == "pass"
    expected_exit = int(not all(results.values()))
    if completed.returncode != expected_exit:
        problems.append(f"unexpected exit {completed.returncode} (expected {expected_exit} from test results)")
    if problems:
        raise TestRunError(f"{runner}: {'; '.join(problems)}\n{detail(completed)}".rstrip())
    return results


def expected_counts(names):
    counts = json.loads(os.environ.get("ARCHBENCH_EXPECTED_TEST_COUNTS", "{}"))
    expected = {name: counts.get(name) for name in names}
    if not expected or any(type(count) is not int or count < 1 for count in expected.values()):
        raise TestRunError(f"declare a positive native_test_counts entry for every selected test: {expected}")
    return expected


def replace_report_dir(workspace, path):
    if not path.resolve().is_relative_to(workspace.resolve()) or path.is_symlink():
        raise TestRunError(f"unsafe report path: {path}")
    if path.exists():
        shutil.rmtree(path)


def native_tool_versions(task, base):
    tool = task.get("native_tool")
    if tool is None:
        return {}

    def version(command):
        try:
            result = run_native(command, base, timeout=30, env=runner_env(task))
        except TestRunError as error:
            return {"executable": command[0], "error": str(error)}
        output = "\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
        return {"executable": command[0], "version_output": output, "exit_code": result.returncode}

    def lookup(name, args):
        try:
            command = executable(name, base)
        except TestRunError as error:
            return {"error": str(error)}
        return version([command, *args])

    settings = {"platform": platform.system(), "machine": platform.machine(),
                "test_timeout_seconds": task.get("native_timeout_seconds", NATIVE_TIMEOUT)}
    if tool == "go":
        return {**settings, "go": lookup("go", ["version"]), "go_toolchain": os.environ.get("GOTOOLCHAIN")}
    if tool == "dotnet":
        dotnet_root = runner_env(task).get("DOTNET_ROOT")
        command = str(Path(dotnet_root) / "dotnet") if dotnet_root else "dotnet"
        return {**settings, "dotnet": lookup(command, ["--version"]), "dotnet_root": dotnet_root}

    java_home = runner_env(task).get("JAVA_HOME")
    settings["jdk"] = lookup(str(Path(java_home) / "bin/java") if java_home else "java", ["-version"])
    settings["java_home"] = java_home
    settings["java_version_override"] = runner_env(task).get("JAVA_VERSION")
    if tool == "maven":
        settings["maven"] = lookup("mvn", ["--version"])
    else:
        override = os.environ.get("ARCHBENCH_GRADLE")
        properties = base / "gradle/wrapper/gradle-wrapper.properties"
        settings["gradle"] = {
            "launcher": "override" if override else "wrapper",
            "override": override,
            "wrapper_properties": properties.read_text(encoding="utf-8") if properties.is_file() else None,
            **(lookup(override, ["--version"]) if override else {"executable": "./gradlew"}),
        }
    return settings
