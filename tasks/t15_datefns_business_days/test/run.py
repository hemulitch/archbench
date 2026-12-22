import sys
import subprocess
from pathlib import Path


if __name__ == "__main__":
    runner = Path(__file__).with_name("run.mjs")
    result = subprocess.run(
        ["node", str(runner), sys.argv[1]], capture_output=True, text=True, timeout=30, check=False
    )
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if result.returncode:
        raise SystemExit(result.returncode)
    print(result.stdout.strip())
