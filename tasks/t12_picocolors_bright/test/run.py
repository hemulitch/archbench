import json
import os
import re
import subprocess
import sys
from pathlib import Path


EXISTING_TESTS = (
    "color matching",
    "format/color nesting",
    "proper wrapping",
    "complex case of wrapping",
    "close sequence replacement",
    "non-string input",
)
FEATURE_TESTS = ("foreground", "background", "nesting", "disabled", "browser", "types")
ANSI_COLOR = re.compile(r"\x1b\[\d+m")


def existing_tests(workspace, env):
    result = subprocess.run(
        ["node", "tests/test.js"], cwd=workspace, env=env, capture_output=True, text=True, timeout=30
    )
    lines = ANSI_COLOR.sub("", result.stdout).splitlines()
    if result.returncode:
        print(result.stderr, file=sys.stderr)
    return {name: f"✓ {name}" in lines and result.returncode == 0 for name in EXISTING_TESTS}


def feature_tests(workspace, env):
    script = Path(__file__).resolve().parents[1] / "hidden_tests" / "bright.cjs"
    results = {}
    for name in FEATURE_TESTS:
        result = subprocess.run(
            ["node", str(script), str(workspace), name],
            cwd=workspace,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode:
            print(result.stderr, file=sys.stderr)
        results[name] = result.returncode == 0
    return results


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    env = {**os.environ, "FORCE_COLOR": "1"}
    env.pop("NO_COLOR", None)
    print(json.dumps({"existing": existing_tests(workspace, env), "feature": feature_tests(workspace, env)}))
