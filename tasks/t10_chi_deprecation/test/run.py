import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


HIDDEN = Path(__file__).parent.parent / "hidden_tests" / "archbench_deprecation_test.go"


def test(workspace, args):
    env = {**os.environ, "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOWORK": "off", "GOFLAGS": "-mod=readonly"}
    run = subprocess.run(
        ["go", "test", "-json", *args], cwd=workspace, env=env, capture_output=True, text=True, timeout=100,
    )
    events = [json.loads(line) for line in run.stdout.splitlines()]
    results = {
        f'{event["Package"]}::{event["Test"]}': event["Action"] == "pass"
        for event in events
        if "Test" in event and event["Action"] in {"pass", "fail"}
    }
    if run.returncode:
        diagnostics = run.stderr + run.stdout
        if "module lookup disabled by GOPROXY=off" in diagnostics:
            raise RuntimeError("Run go mod download github.com/lestrrat-go/sfv@v1.0.0 github.com/lestrrat-go/blackmagic@v1.0.4 before testing.")
        if any(event["Action"] == "fail" and "Test" not in event for event in events):
            results["go test::package result"] = False
        if not results:
            raise RuntimeError(diagnostics[-5000:])
    return results


def main(workspace):
    existing = test(workspace, ["./..."])
    hidden = workspace / "middleware" / HIDDEN.name
    shutil.copyfile(HIDDEN, hidden)
    try:
        feature = test(workspace, ["./middleware", "-run", "^TestArchBenchDeprecation"])
    finally:
        hidden.unlink()
    print(json.dumps({"existing": existing, "feature": feature}))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
