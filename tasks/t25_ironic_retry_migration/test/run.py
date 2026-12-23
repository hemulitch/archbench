import json
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    probe = Path(__file__).with_name("probe.py")
    results = {}
    for mode, group in (("compatible", "existing"), ("target", "feature")):
        process = subprocess.run(
            [sys.executable, "-I", str(probe), sys.argv[1], mode],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if process.returncode:
            raise SystemExit(process.stderr)
        results[group] = json.loads(process.stdout)
    print(json.dumps(results))
