import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def run_tests(workspace, args, working_dir):
    env = {**os.environ, "PYTHONPATH": str(workspace / "lib")}
    with tempfile.TemporaryDirectory() as temporary:
        report = Path(temporary) / "results.xml"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             f"--junitxml={report}", *map(str, args)],
            cwd=working_dir, env=env, capture_output=True, text=True, timeout=90,
        )
        if result.returncode not in (0, 1) or not report.is_file():
            raise RuntimeError(result.stdout + result.stderr)
        return {
            f"{case.get('classname')}::{case.get('name')}":
            not any(node.tag in {"failure", "error", "skipped"} for node in case)
            for case in ET.parse(report).getroot().iter("testcase")
        }


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    task = Path(__file__).resolve().parents[1]
    existing = run_tests(workspace, [
        "-W", "ignore::DeprecationWarning", "-k",
        "test_omit_returning_ok or test_base_class_upsert",
        "test/orm/dml/test_bulk_statements.py",
    ], workspace)
    feature = run_tests(workspace, [
        "-W", "ignore::DeprecationWarning", task / "hidden_tests/test_feature_upsert_refresh.py",
    ], task)
    print(json.dumps({"existing": existing, "feature": feature}))
