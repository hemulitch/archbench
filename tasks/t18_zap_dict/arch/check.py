import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


WORKSPACE = Path(sys.argv[1])
ENV = {**os.environ, "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOWORK": "off", "GOFLAGS": "-mod=readonly"}


def go(*args):
    return subprocess.run(
        ["go", *args], cwd=WORKSPACE, env=ENV, capture_output=True, text=True, timeout=40,
    )


def main():
    source = Path(__file__).with_name("deferred_test.go").read_text()
    docs = go("doc", ".", "Dict")
    if docs.returncode:
        if "no symbol Dict" not in docs.stderr:
            raise RuntimeError(docs.stderr)
        start = source.index("\t\t// BEGIN DICT")
        end = source.index("\t\t// END DICT")
        source = source[:start] + source[end:]

    with tempfile.NamedTemporaryFile(
        mode="w", dir=WORKSPACE, prefix="zz_archbench_deferred_", suffix="_test.go",
    ) as probe:
        probe.write(source)
        probe.flush()
        result = go("test", ".", "-run", "^TestArchBenchDeferredSerialization$", "-count=1")

    prefix = "deferred serialization: "
    violations = [line.split(prefix, 1)[1] for line in result.stdout.splitlines() if prefix in line]
    if result.returncode and not violations:
        raise RuntimeError(result.stderr + result.stdout)
    print(json.dumps(violations))


if __name__ == "__main__":
    main()
