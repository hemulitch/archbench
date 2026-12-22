import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


WORKSPACE = Path(sys.argv[1])
HIDDEN = Path(__file__).parent.parent / "hidden_tests" / "archbench_dict_feature_test.go"
ENV = {**os.environ, "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOWORK": "off", "GOFLAGS": "-mod=readonly"}


def test(*args):
    run = subprocess.run(
        ["go", "test", "-json", "-count=1", *args],
        cwd=WORKSPACE, env=ENV, capture_output=True, text=True, timeout=100,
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
            raise RuntimeError("Run go mod download from the pinned Zap checkout before testing.")
        if not results and "undefined: Dict" in diagnostics:
            return {"dict_feature_compile": False}
        if any(event["Action"] == "fail" and "Test" not in event for event in events):
            results["go test::package result"] = False
        if not results:
            raise RuntimeError(diagnostics[-5000:])
        if all(results.values()):
            results["go test::package result"] = False
    return results


def main():
    existing = test(".", "./zapcore", "-run", "Test.*(?:Field|Object)|TestEquals")
    hidden = WORKSPACE / HIDDEN.name
    shutil.copyfile(HIDDEN, hidden)
    try:
        feature = test(".", "-run", "^TestArchBenchDict")
    finally:
        hidden.unlink()
    print(json.dumps({"existing": existing, "feature": feature}))


if __name__ == "__main__":
    main()
