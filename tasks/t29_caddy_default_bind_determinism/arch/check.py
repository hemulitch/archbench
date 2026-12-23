import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from run import test_probe  # noqa: E402


def check(workspace):
    name = "TestArchBenchDefaultBindCanonicalJSON"
    results, output = test_probe(workspace, name)
    if results[name]:
        return []

    marker = "ARCHBENCH_LISTENER_ORDER: "
    violations = sorted({line.split(marker, 1)[1] for line in output.splitlines() if marker in line})
    if not violations:
        raise RuntimeError(f"Caddy architecture probe failed: {output[-1500:]}")
    return violations


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
