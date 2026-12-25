import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from gradle_probe import run_gradle_tests
from fixtures import install_fixture

MODULE = 'server'
PKG = 'org.opensearch.action.search'
TEST_DIR = MODULE + "/src/test/java/" + PKG.replace(".", "/")

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchCursorSnapshotTests.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, ('org.opensearch.action.search.ArchBenchCursorSnapshotTests',), flags=("--build-cache",), timeout=1140)
    print(json.dumps([] if all(results.values()) else ['_shard_doc continuation was accepted without a PIT']))
