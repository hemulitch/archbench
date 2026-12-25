import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "test"))
from run import MODULE, PKG, SUITE, TEST_DIR, install_fixture, run_gradle_tests

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchCoalescingTest.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_gradle_tests(workspace, MODULE, (f"{PKG}.{fixture.stem}",), suite=SUITE,
                                   reports_dir=f"build/reports/{SUITE}/results")
    print(json.dumps([] if all(results.values()) else [
        "A second request started an extra load while the first load was still pending",
    ]))
