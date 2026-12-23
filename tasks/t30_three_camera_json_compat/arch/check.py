import json
import subprocess
import sys
from pathlib import Path


PROBE = Path(__file__).resolve().parents[1] / "hidden_tests" / "camera.mjs"


if __name__ == "__main__":
    compatible = json.loads(
        subprocess.check_output(["node", str(PROBE), sys.argv[1], "legacy"], text=True, timeout=30)
    )
    print(json.dumps([] if compatible else ["ObjectLoader did not preserve the camera default for older JSON"]))
