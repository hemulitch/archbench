import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from maven_probe import run_maven_tests
from fixtures import install_fixture

MODULE = 'debezium-connector-postgres'
PKG = 'io.debezium.connector.postgresql.junit'
TEST_DIR = MODULE + "/src/test/java/" + PKG.replace(".", "/")

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchWalMembershipTest.java"
    with install_fixture(workspace / TEST_DIR, fixture):
        results = run_maven_tests(workspace, MODULE, ('ArchBenchWalMembershipTest',), ("-DskipITs", "-s", str(TASK / "test/maven-settings.xml")), reactor=True, timeout=1140)
    print(json.dumps([] if all(results.values()) else ['Replay no longer recognized an early LSN from the location phase']))
