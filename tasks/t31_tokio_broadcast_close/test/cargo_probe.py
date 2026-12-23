import os
import re
import shutil
import subprocess
from pathlib import Path


TEST_ROOT = Path(__file__).resolve().parent
ARCHITECTURE_TESTS = (
    "single_capacity_recvs_after_drop_1",
    "single_capacity_recvs_after_drop_2",
    "dropping_sender_does_not_overwrite",
    "lagging_receiver_recovers_after_wrap_closed_1",
    "lagging_receiver_recovers_after_wrap_closed_2",
)

RESULT = re.compile(r"^test (\w+)(?: - should panic)? \.\.\. (ok|FAILED)$", re.M)


def test(workspace, suites, filters):
    shutil.copyfile(TEST_ROOT / "Cargo.lock", workspace / "Cargo.lock")
    suite_args = [arg for suite in suites for arg in ("--test", suite)]
    process = subprocess.run(
        [
            "cargo", "test", "--offline", "--locked", "-p", "tokio@1.20.1",
            "--features", "sync", *suite_args, "--no-fail-fast", "--", *filters,
        ],
        cwd=workspace, capture_output=True, text=True, timeout=50, check=False,
        env={**os.environ, "CARGO_TARGET_DIR": str(TEST_ROOT / "target"), "CARGO_TERM_COLOR": "never"},
    )
    outcomes = {name: result == "ok" for name, result in RESULT.findall(process.stdout)}
    if not outcomes or (process.returncode and all(outcomes.values())):
        raise RuntimeError(f"Tokio broadcast test execution failed: {process.stderr[-3000:]}")
    return outcomes
