import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test"))
from go_env import go_env


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    generated = Path("_examples/todo/generated.go")
    saved_output = (workspace / generated).read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "gqlgen"
        shutil.copytree(workspace, copy, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        result = subprocess.run(
            ["go", "generate", "./todo"], cwd=copy / "_examples", env=go_env(),
            capture_output=True, text=True, timeout=45, check=False,
        )
        if result.returncode:
            raise RuntimeError(f"Todo generator failed: {result.stderr.strip()}")
        differences = (copy / generated).read_bytes() != saved_output

    messages = ["The Todo example's tracked Go output differs after normal regeneration"] if differences else []
    print(json.dumps(messages))
