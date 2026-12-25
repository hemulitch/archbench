import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from go_probe import architecture_result

if __name__ == "__main__":
    print(json.dumps(architecture_result(
        Path(sys.argv[1]), './rollout', TASK / "arch/archbench_arch_test.go",
        'TestArchBenchCanaryAbortWithoutMessage', 'The controller did not abort a canary because its diagnostic reason was empty',
    )))
