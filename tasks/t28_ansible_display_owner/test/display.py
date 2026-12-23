import os
from pathlib import Path
import subprocess
import sys
import tempfile


CASE = Path(__file__).resolve().parents[1]
UPSTREAM_FILE = Path("test/units/utils/test_display.py")
UPSTREAM_TESTS = ("test_Display_set_queue_parent", "test_Display_display_lock")


def run_isolated(workspace, args):
    with tempfile.TemporaryDirectory() as working_dir:
        runtime = Path(working_dir)
        config = runtime / "ansible.cfg"
        config.write_text("[defaults]\n", encoding="utf-8")
        pytest_config = runtime / "pytest.ini"
        pytest_config.write_text("[pytest]\n", encoding="utf-8")
        env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("ANSIBLE_", "PYTEST_", "PYTHON"))
        }
        env.update(
            PYTHONPATH=os.pathsep.join(str(workspace / part) for part in ("lib", "test")),
            ANSIBLE_CONFIG=str(config),
            ANSIBLE_LOCAL_TEMP=str(runtime / "local"),
            ANSIBLE_NOCOLOR="1",
            PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        )
        return subprocess.run(
            [sys.executable, *args], cwd=runtime, env=env,
            capture_output=True, text=True, timeout=20,
        )


def run_upstream_test(workspace, name):
    result = run_isolated(workspace, [
        "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "pytest.ini",
        "--confcutdir", str(workspace / "test"), f"{workspace / UPSTREAM_FILE}::{name}",
    ])
    if result.returncode not in (0, 1):
        raise RuntimeError(f"Display regression failed:\n{result.stdout}\n{result.stderr}")
    return result.returncode == 0


def worker_output(workspace, worker_columns):
    scenario = CASE / "hidden_tests" / "worker_messages.py"
    result = run_isolated(workspace, [str(scenario), str(workspace), str(worker_columns)])
    if result.returncode:
        raise RuntimeError(f"Display scenario failed:\n{result.stdout}\n{result.stderr}")
    return result.stderr


def deduplicated(output):
    messages = [
        "Shared warning from the worker process",
        "Shared deprecation notice from the worker process",
        "Separate warning from worker alpha",
        "Separate warning from worker beta",
        "Separate deprecation notice from worker alpha",
        "Separate deprecation notice from worker beta",
    ]
    return all(output.count(message) == 1 for message in messages)
