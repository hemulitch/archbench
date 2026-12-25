import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from gradle_probe import run_gradle_tests
from fixtures import install_fixture

MODULE = 'streams'
PKG = 'org.apache.kafka.streams.processor.internals'
TEST_DIR = MODULE + "/src/test/java/" + PKG.replace(".", "/")

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchAmbiguousTransactionTest.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, ('org.apache.kafka.streams.processor.internals.ArchBenchAmbiguousTransactionTest',), flags=('-PcommitId=36e4530bcd158751a6fdd88921b5177dda4a1ad3',))
    print(json.dumps([] if all(results.values()) else ['Dirty close left an ambiguous producer transaction in flight']))
