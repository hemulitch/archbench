import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    probe = Path(__file__).with_name("browser.cjs")
    result = subprocess.run(
        ["node", str(probe), sys.argv[1]], capture_output=True, text=True, timeout=30, check=False
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    print(result.stdout.strip())
