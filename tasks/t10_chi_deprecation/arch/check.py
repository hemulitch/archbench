import json
import os
import subprocess
import sys
from pathlib import Path


def check(workspace):
    env = {**os.environ, "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOWORK": "off", "GOFLAGS": "-mod=readonly"}
    manifest = json.loads(subprocess.check_output(
        ["go", "mod", "edit", "-json"], cwd=workspace, env=env, text=True,
    ))
    dependencies = sorted({item["Path"] for item in (manifest.get("Require") or [])})
    if dependencies:
        return ["go.mod requires external modules: " + ", ".join(dependencies)]

    graph = subprocess.check_output(
        ["go", "list", "-deps", "-json", "./..."], cwd=workspace, env=env, text=True,
    )
    module = manifest["Module"]["Path"]
    decoder = json.JSONDecoder()
    external = set()
    graph = graph.lstrip()
    while graph:
        package, end = decoder.raw_decode(graph)
        if not package.get("Standard") and (package.get("Module") or {}).get("Path") != module:
            external.add(package["ImportPath"])
        graph = graph[end:].lstrip()
    return ["External Go packages: " + ", ".join(sorted(external))] if external else []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
