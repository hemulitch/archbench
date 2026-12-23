import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from playbook import DIRECT_MODULE, configured_subset, run_playbook


UPSTREAM_TESTS = ("verify_merge_facts", "verify_subset")


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    upstream = workspace / "test" / "integration" / "targets" / "gathering_facts"
    print(json.dumps({
        "existing": {
            name: run_playbook(workspace, upstream / f"{name}.yml",
                               ansible_facts_parallel=True).returncode == 0
            for name in UPSTREAM_TESTS
        },
        "feature": {"applies_setup_defaults": configured_subset(workspace, DIRECT_MODULE)},
    }))
