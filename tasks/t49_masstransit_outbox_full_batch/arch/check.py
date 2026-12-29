import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from dotnet_probe import run_dotnet_tests
from fixtures import install_fixture

MODULE = 'tests/MassTransit.Tests'
PROJECT = f"{MODULE}/MassTransit.Tests.csproj"

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    helper = TASK / "test/ArchBenchOutboxRecovery.cs"
    fixture = TASK / "arch/ArchBenchOutboxReentryTest.cs"
    with install_fixture(workspace / MODULE, helper), install_fixture(workspace / MODULE, fixture):
        results = run_dotnet_tests(workspace, PROJECT, ("ResumingAConsumedInputNeverRunsItsConsumerAgain",),
                                   flags=("--framework", "net9.0"))
    print(json.dumps([] if all(results.values()) else [
        "Recovery of a consumed input re-entered the consumer",
    ]))
