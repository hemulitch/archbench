import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


FIXTURES = Path(__file__).resolve().parents[1] / "hidden_tests"
DIRECT_MODULE = "ansible.builtin.setup"
REDIRECTED_MODULE = "archbench.facts.host_setup"

# Run the playbook CLI without the historical entry point's ~/.ansible setup.
PLAYBOOK_CLI = """
import sys
from ansible.cli.playbook import PlaybookCLI

cli = PlaybookCLI(["ansible-playbook", *sys.argv[1:]])
cli.parse()
sys.exit(cli.run())
"""


def run_playbook(workspace, playbook, **variables):
    with tempfile.TemporaryDirectory() as working_dir:
        runtime = Path(working_dir)
        config = runtime / "ansible.cfg"
        config.write_text("[defaults]\n", encoding="utf-8")
        env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("ANSIBLE_", "PYTHON"))
        }
        env.update(
            PYTHONPATH=str(workspace / "lib"),
            ANSIBLE_CONFIG=str(config),
            ANSIBLE_LOCAL_TEMP=str(runtime / "local"),
            ANSIBLE_REMOTE_TMP=str(runtime / "remote"),
            ANSIBLE_COLLECTIONS_PATHS=str(FIXTURES / "collections"),
        )
        return subprocess.run(
            [sys.executable, "-c", PLAYBOOK_CLI, "-i", "localhost,", "-c", "local",
             str(playbook), "-e", json.dumps({"ansible_python_interpreter": sys.executable, **variables})],
            cwd=runtime, env=env, capture_output=True, text=True, timeout=30,
        )


def configured_subset(workspace, module):
    result = run_playbook(workspace, FIXTURES / "gather.yml", ansible_facts_modules=[module])
    if result.returncode == 0:
        return True
    if result.returncode == 2 and "ARCHBENCH_FACT_SUBSET_MISMATCH" in result.stdout:
        return False
    raise RuntimeError(f"Ansible playbook failed:\n{result.stdout}\n{result.stderr}")
