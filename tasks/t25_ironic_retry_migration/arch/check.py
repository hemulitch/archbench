import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from probe import enable_dependencies, lifecycle_checks


if __name__ == "__main__":
    enable_dependencies("compatible")
    expected = {
        "gets metadata without a failure": [],
        "retries one transient Glance failure": [1.0],
        "propagates the error with retries disabled": [],
        "propagates the error after exhausting retries": [1.0, 1.0],
    }
    messages = [
        f"{label}: expected waits {expected[label]} seconds, got {waits}"
        for label, (_, _, waits) in lifecycle_checks(Path(sys.argv[1])).items()
        if waits != expected[label]
    ]
    print(json.dumps(messages))
