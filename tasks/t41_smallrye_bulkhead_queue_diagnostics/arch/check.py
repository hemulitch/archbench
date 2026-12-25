import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "test"))
from run import MODULE, TEST_DIR, install_fixture, run_maven_tests

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchBulkheadIsolationTest.java"
    with install_fixture(workspace / MODULE / TEST_DIR, fixture):
        results = run_maven_tests(workspace, MODULE, (fixture.stem,), reactor=True)
    print(json.dumps([] if all(results.values()) else [
        "A full bulkhead rejected a call to a different protected operation",
    ]))
