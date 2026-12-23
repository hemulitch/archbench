import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


PACKAGE = "caddyconfig/httpcaddyfile"
TEST_FILE = Path(__file__).resolve().parents[1] / "hidden_tests/archbench_default_bind_test.go"
ENV = {**os.environ, "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOWORK": "off"}


def test(workspace, pattern=None):
    go = os.environ.get("ARCHBENCH_CADDY_GO", "go")
    args = [go, "test", "-mod=readonly", "-json", "-count=1", f"./{PACKAGE}"]
    if pattern is not None:
        args.extend(("-run", pattern))

    run = subprocess.run(args, cwd=workspace, env=ENV, capture_output=True, text=True, timeout=300)
    events = [json.loads(line) for line in run.stdout.splitlines()]
    results = {
        event["Test"]: event["Action"] == "pass"
        for event in events
        if "Test" in event and event["Action"] in {"pass", "fail"}
    }
    output = "".join(event.get("Output", "") for event in events)
    if not results or (run.returncode and all(results.values())):
        detail = (run.stderr + output).strip()
        raise RuntimeError(f"Caddy test setup failed. Use Go 1.18 and prefetch modules. {detail[-3000:]}")
    return results, output


def test_probe(workspace, test_name):
    probe = workspace / PACKAGE / TEST_FILE.name
    shutil.copyfile(TEST_FILE, probe)
    try:
        results, output = test(workspace, f"^{test_name}$")
    finally:
        probe.unlink()
    if test_name not in results:
        raise RuntimeError(f"Go test did not run {test_name}")
    return results, output


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    existing, _ = test(workspace)
    feature, _ = test_probe(workspace, "TestArchBenchDefaultBindMembership")
    print(json.dumps({"existing": existing, "feature": feature}))
