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
    fixture = TASK / "hidden_tests/ArchBenchOutboxPageTest.cs"
    feature_name = "CompletesOnlyWhenTheLastPageFitsTheLimit"
    with install_fixture(workspace / MODULE, helper), install_fixture(workspace / MODULE, fixture):
        results = run_dotnet_tests(workspace, PROJECT, (
            "When_multiple_deliveries_of_the_same_message_occur", feature_name,
        ), flags=("--framework", "net9.0"))
    feature = {key: value for key, value in results.items() if feature_name in key}
    existing = {key: value for key, value in results.items() if key not in feature}
    print(json.dumps({"existing": existing, "feature": feature}))
