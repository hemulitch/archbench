import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "test"))
from run import FLAGS, MODULE, TEST_DIR, install_fixture, run_maven_tests

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/TestArchBenchTolerantReader.java"
    with install_fixture(workspace / MODULE / TEST_DIR, fixture):
        results = run_maven_tests(workspace, MODULE, (fixture.stem,), FLAGS)
    print(json.dumps([] if all(results.values()) else [
        "Fast reader lost writer-only field skipping after changing the expected schema",
    ]))
