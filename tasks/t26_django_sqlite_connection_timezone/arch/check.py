import json
import subprocess
import sys
from pathlib import Path


def main():
    query = Path(__file__).resolve().parents[1] / "hidden_tests" / "query.py"
    result = subprocess.check_output(
        [sys.executable, "-I", str(query), sys.argv[1], "utc_archive"], text=True, timeout=30,
    )
    violations = [
        f"{operation} on utc_archive used a different storage time zone"
        for operation, passed in json.loads(result).items()
        if not passed
    ]
    print(json.dumps(violations))


if __name__ == "__main__":
    main()
