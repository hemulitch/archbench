import json
import re
import subprocess
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
from go_env import go_env


if __name__ == "__main__":
    examples = Path(sys.argv[1]) / "_examples"
    result = subprocess.run(
        ["go", "test", "./todo", "-json", "-count=1"], cwd=examples,
        env=go_env(), capture_output=True, text=True, timeout=180, check=False,
    )
    existing = {"TestTodo": False, "TestSkipAndIncludeDirectives": False}
    for line in result.stdout.splitlines():
        event = json.loads(line)
        test = event.get("Test")
        if test in existing:
            existing[test] = event["Action"] == "pass"
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        existing = dict.fromkeys(existing, False)

    generated = (examples / "todo/generated.go").read_text(encoding="utf-8")
    initializers = re.findall(r"^\s*args := map\[string\](any|interface\{\})\{\}\s*$", generated, re.M)
    feature = {"Todo argument parsers initialize maps using any": initializers == ["any"] * 8}
    print(json.dumps({"existing": existing, "feature": feature}))
