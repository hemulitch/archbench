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
    fixture = TASK / "hidden_tests/ArchBenchTransactionDiagnosticsTest.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, ('org.apache.kafka.streams.processor.internals.StreamsProducerTest', 'org.apache.kafka.streams.processor.internals.ArchBenchTransactionDiagnosticsTest'), flags=('-PcommitId=36e4530bcd158751a6fdd88921b5177dda4a1ad3',))
    feature = {key: value for key, value in results.items() if key.startswith(f"{PKG}.{fixture.stem}::")}
    existing = {key: value for key, value in results.items() if key not in feature}
    print(json.dumps({"existing": existing, "feature": feature}))
