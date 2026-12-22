import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    check = Path(__file__).with_name("check.cjs")
    done = subprocess.run(
        ["node", str(check), sys.argv[1]], capture_output=True, text=True, timeout=30,
    )
    if done.returncode:
        raise SystemExit(done.stderr.strip())
    print(done.stdout.strip())
