import json
import os
import subprocess
import sys
from pathlib import Path


WORKSPACE = Path(sys.argv[1])
QUERY = Path(__file__).resolve().parents[1] / "hidden_tests" / "query.py"


def main():
    regression = subprocess.run(
        [sys.executable, "tests/runtests.py", "timezones", "--settings=test_sqlite", "--parallel=1", "--noinput"],
        cwd=WORKSPACE,
        env={**os.environ, "PYTHONPATH": str(WORKSPACE)},
        capture_output=True,
        text=True,
        timeout=120,
    )
    if "Ran " not in regression.stderr:
        raise RuntimeError(regression.stderr + regression.stdout)
    feature = subprocess.check_output(
        [sys.executable, "-I", str(QUERY), str(WORKSPACE), "default"], text=True, timeout=30,
    )
    print(json.dumps({"existing": {"Django timezones suite": regression.returncode == 0}, "feature": json.loads(feature)}))


if __name__ == "__main__":
    main()
