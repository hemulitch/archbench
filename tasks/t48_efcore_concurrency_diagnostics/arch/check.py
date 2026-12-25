import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "test"))
from run import MODULE, PROJECT, install_fixture, run_dotnet_tests

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "arch/ArchBenchConflictRejectsBatch.cs"
    with install_fixture(workspace / MODULE, fixture):
        results = run_dotnet_tests(workspace, PROJECT, ("StaleWriteRollsBackOtherChangesInSameSave",))
    print(json.dumps([] if all(results.values()) else [
        "SaveChanges did not reject or roll back the batch when a row version was stale",
    ]))
