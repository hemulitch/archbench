import json
import subprocess
import sys
from pathlib import Path


PROBE = Path(__file__).resolve().parents[1] / "hidden_tests" / "materials.mjs"


def run(mode):
    return json.loads(subprocess.check_output(["node", str(PROBE), sys.argv[1], mode], text=True, timeout=30))


if __name__ == "__main__":
    print(json.dumps({"existing": run("regression"), "feature": run("feature")}))
