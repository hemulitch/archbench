import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1] / "bench"))
from dotnet_probe import run_dotnet_tests
from fixtures import install_fixture

MODULE = "test/EFCore.Sqlite.FunctionalTests"
PROJECT = f"{MODULE}/EFCore.Sqlite.FunctionalTests.csproj"

if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    fixture = TASK / "hidden_tests/ArchBenchConcurrencyDiagnostics.cs"
    with install_fixture(workspace / MODULE, fixture):
        results = run_dotnet_tests(workspace, PROJECT, (
            "Delete_works_for_in_memory_database",
            "ExposesExpectedAndActualRows",
        ))
    feature = {key: value for key, value in results.items() if "ExposesExpectedAndActualRows" in key}
    existing = {key: value for key, value in results.items() if key not in feature}
    print(json.dumps({"existing": existing, "feature": feature}))
