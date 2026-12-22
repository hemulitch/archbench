import gzip
import json
import sys
import tomllib
from importlib.abc import MetaPathFinder
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


class WithoutZstandard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.partition(".")[0] == "zstandard":
            raise ModuleNotFoundError(f"No module named {fullname!r}", name=fullname)


def check(workspace):
    project = tomllib.loads((workspace / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if "dependencies" in project.get("dynamic", []):
        raise ValueError("cannot determine dynamic package dependencies")

    violations = []
    if any(canonicalize_name(Requirement(dep).name) == "zstandard" for dep in project.get("dependencies", [])):
        violations.append("zstandard is listed as a required dependency of HTTPX")

    sys.path.insert(0, str(workspace))
    sys.meta_path.insert(0, WithoutZstandard())
    try:
        import httpx

        with httpx.Client(trust_env=False) as client:
            encodings = client.headers["accept-encoding"].replace(" ", "").split(",")
        response = httpx.Response(200, headers={"Content-Encoding": "gzip"}, content=gzip.compress(b"ok"))
    except ModuleNotFoundError as error:
        if (error.name or "").partition(".")[0] != "zstandard":
            raise
        violations.append("HTTPX requires zstandard even for a request without zstd")
        return violations

    if "zstd" in encodings:
        violations.append("HTTPX advertises zstd without the zstandard dependency")
    if response.content != b"ok":
        violations.append("HTTPX cannot decode gzip without the zstandard dependency")
    return violations


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
