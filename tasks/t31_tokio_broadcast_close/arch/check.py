import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from cargo_probe import ARCHITECTURE_TESTS, test


if __name__ == "__main__":
    outcomes = test(Path(sys.argv[1]), ("sync_broadcast",), ("--exact", *ARCHITECTURE_TESTS))
    if set(outcomes) != set(ARCHITECTURE_TESTS):
        raise RuntimeError("The closed-channel contract tests did not all execute")
    print(json.dumps([
        f"{name}: the closed channel did not preserve the receiver's buffered or lagged values"
        for name in ARCHITECTURE_TESTS
        if not outcomes[name]
    ]))
