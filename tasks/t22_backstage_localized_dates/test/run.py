import os
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    test_dir = Path(__file__).parent
    modules = test_dir / "node_modules"
    if not (modules / "luxon").is_dir():
        raise SystemExit(f"Install dependencies with npm ci --prefix {test_dir} --ignore-scripts")
    result = subprocess.run(
        ["node", str(test_dir / "run.cjs"), sys.argv[1]],
        env={**os.environ, "NODE_PATH": str(modules)},
        capture_output=True, text=True, timeout=30,
    )
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if result.returncode:
        raise SystemExit(result.returncode)
    print(result.stdout.strip())
