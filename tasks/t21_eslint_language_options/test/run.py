import os
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    test_dir = Path(__file__).parent
    modules = test_dir / "node_modules"
    if not (modules / "mocha").is_dir():
        raise SystemExit("Install ESLint test dependencies with npm ci as described in arch/rule.md.")
    done = subprocess.run(
        ["node", str(test_dir / "run.cjs"), sys.argv[1]],
        env={**os.environ, "NODE_PATH": str(modules)},
        capture_output=True, text=True, timeout=90,
    )
    if done.returncode:
        raise SystemExit(done.stderr.strip() or done.stdout.strip())
    print(done.stdout.strip())
