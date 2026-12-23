import json
import subprocess
import sys
from pathlib import Path


PROBE = Path(__file__).resolve().parents[1] / "hidden_tests" / "materials.mjs"


if __name__ == "__main__":
    results = json.loads(
        subprocess.check_output(["node", str(PROBE), sys.argv[1], "resources"], text=True, timeout=30)
    )
    print(json.dumps([f"Resource identity changed: {name}" for name, passed in results.items() if not passed]))
