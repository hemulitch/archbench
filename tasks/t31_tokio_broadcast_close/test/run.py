import json
import shutil
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
from cargo_probe import ARCHITECTURE_TESTS, test


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    hidden = Path(__file__).resolve().parents[1] / "hidden_tests/resubscribe.rs"
    feature = workspace / "tokio/tests/archbench_broadcast_feature.rs"
    shutil.copyfile(hidden, feature)
    try:
        filters = [item for name in ARCHITECTURE_TESTS for item in ("--skip", name)]
        outcomes = test(workspace, ("sync_broadcast", "archbench_broadcast_feature"), filters)
    finally:
        feature.unlink()
    new_check = "resubscribe_to_closed_channel"
    print(json.dumps({
        "feature": {new_check: outcomes.pop(new_check, False)},
        "existing": outcomes,
    }))
