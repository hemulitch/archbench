import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from go_probe import feature_result

if __name__ == "__main__":
    print(json.dumps(feature_result(
        Path(sys.argv[1]), './runtime', TASK / "hidden_tests/archbench_feature_test.go",
        ('TestAnnotateContext_SupportsTimeouts', 'TestAnnotateContext_PerServeMuxDefaultTimeout', 'TestAnnotateContext_ZeroTimeout'), 'TestArchBenchRepeatedTimeout',
    )))
