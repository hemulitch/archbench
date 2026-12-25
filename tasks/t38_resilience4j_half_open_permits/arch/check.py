import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "test"))
from run import MODULE, PKG, TEST_DIR, install_fixture, run_gradle_tests

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchHalfOpenPermitTest.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, (f"{PKG}.{fixture.stem}",))
    print(json.dumps([] if all(results.values()) else [
        "The call that transitioned to HALF_OPEN did not count against the probe permit budget",
    ]))
