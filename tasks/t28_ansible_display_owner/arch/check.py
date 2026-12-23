import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from display import deduplicated, worker_output


def check(workspace):
    parent_width_output = worker_output(workspace, 120)
    if not deduplicated(parent_width_output):
        return []
    narrow_workers_output = worker_output(workspace, 32)
    if parent_width_output != narrow_workers_output:
        return ["The worker's terminal width changed how the parent rendered a message"]
    return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
