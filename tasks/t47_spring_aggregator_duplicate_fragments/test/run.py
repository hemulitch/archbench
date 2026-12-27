import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from gradle_probe import run_gradle_tests
from fixtures import install_fixture

MODULE = "spring-integration-core"
PKG = "org.springframework.integration.aggregator"
TEST_DIR = MODULE + "/src/test/java/" + PKG.replace(".", "/")

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "hidden_tests/ArchBenchDuplicateFragmentsTests.java"
    feature_name = f"{PKG}.{fixture.stem}"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, (f"{PKG}.SequenceSizeReleaseStrategyTests", feature_name), flags=("-x", "updateCopyrights", "-I", str(TASK / "test/reports.gradle")))
    feature = {key: value for key, value in results.items() if key.startswith(f"{feature_name}::")}
    existing = {key: value for key, value in results.items() if key not in feature}
    print(json.dumps({"existing": existing, "feature": feature}))
