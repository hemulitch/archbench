import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from fixtures import install_fixture
from maven_probe import run_maven_tests

MODULE = "core/camel-core"
TEST_DIR = "src/test/java/org/apache/camel/processor"
FLAGS = ("-Dcheckstyle.skip", "-Dspotless.skip", "-Dlicense.skipAddLicense")

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "hidden_tests/ArchBenchClaimCheckRetryTest.java"
    with install_fixture(workspace / MODULE / TEST_DIR, fixture):
        results = run_maven_tests(workspace, MODULE, ("ClaimCheckEipGetSetTest", fixture.stem), FLAGS, reactor=True)
    feature = {key: value for key, value in results.items() if f".{fixture.stem}::" in key}
    existing = {key: value for key, value in results.items() if key not in feature}
    print(json.dumps({"existing": existing, "feature": feature}))
