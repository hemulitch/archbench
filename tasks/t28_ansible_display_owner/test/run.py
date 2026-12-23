import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from display import UPSTREAM_TESTS, deduplicated, run_upstream_test, worker_output


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    print(json.dumps({
        "existing": {name: run_upstream_test(workspace, name) for name in UPSTREAM_TESTS},
        "feature": {"deduplicates_worker_messages": deduplicated(worker_output(workspace, 120))},
    }))
