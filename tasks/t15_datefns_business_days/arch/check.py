import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    runner = Path(__file__).with_name("probe.mjs")
    result = subprocess.run(
        ["node", str(runner), sys.argv[1]], capture_output=True, text=True, timeout=30, check=False
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    print(result.stdout.strip())
