import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from playbook import DIRECT_MODULE, REDIRECTED_MODULE, configured_subset


def check(workspace):
    if not configured_subset(workspace, DIRECT_MODULE):
        return []
    if not configured_subset(workspace, REDIRECTED_MODULE):
        return ["Defaults for ansible.builtin.setup were lost through the collection redirect"]
    return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
