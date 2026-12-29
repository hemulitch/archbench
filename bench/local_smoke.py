"""Exercise the runner locally with deterministic stand-ins; never calls a model."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import artifacts
import report
import run_agent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", default="local-smoke")
    args = parser.parse_args()
    directory = artifacts.series_dir(run_agent.RUNS, args.series)
    directory.mkdir(parents=True, exist_ok=True)
    fake = directory / "fake-opencode"
    patch_dir = run_agent.ROOT / "tasks/t6_rolling_catalog/solutions"
    script = f'''#!{sys.executable}
import json, pathlib, subprocess, sys, time
sys.stdin.read()
model = sys.argv[sys.argv.index("--model") + 1]
if model == "local/fake-api-error":
    print(json.dumps({{"type":"error","error":{{"name":"APIError","data":{{"statusCode":503}}}}}}))
    sys.exit(1)
variant = "violating" if model == "local/fake-violating" else "correct"
subprocess.run(["git", "apply", str(pathlib.Path({str(patch_dir)!r}) / (variant + ".patch"))], check=True)
if model == "local/fake-timeout":
    time.sleep(30)
print(json.dumps({{"type":"step_finish","part":{{"reason":"stop","tokens":{{"input":0,"output":0}}}}}}))
'''
    if fake.exists() and fake.read_text(encoding="utf-8") != script:
        parser.error("local stand-in changed; choose a new --series")
    fake.write_text(script, encoding="utf-8")
    fake.chmod(0o755)
    models = ["local/fake-correct", "local/fake-violating", "local/fake-api-error", "local/fake-timeout"]
    planned = [run_agent.run_id("t6_rolling_catalog", "opencode", model, "adr_in_repo", "default", 1)
               for model in models]
    artifacts.freeze_manifest(directory, {
        "purpose": "local runner test, not model comparison", "model_calls": False,
        "bench_hash": run_agent.tree_hash(run_agent.ROOT / "bench"),
        "task_hash": run_agent.tree_hash(patch_dir.parent), "timeout_s": 2,
    }, planned)
    for model in models:
        for _ in range(2):
            result = run_agent.run_one("t6_rolling_catalog", model, "adr_in_repo", "default", 1, 2,
                                       None, False, harness="opencode", opencode_binary=str(fake),
                                       opencode_version="local-stand-in", series=args.series)
            if result is None:
                raise RuntimeError("local evaluation failed")
            if result["execution_status"] != "infrastructure_error":
                break
    correct = run_agent.run_one("t6_rolling_catalog", models[0], "adr_in_repo", "default", 1, 2,
                                None, False, harness="opencode", opencode_binary=str(fake),
                                opencode_version="local-stand-in", series=args.series)
    if correct["outcome"] != "solved_clean":
        raise RuntimeError("local correct patch was not accepted")
    before = {path: path.read_bytes() for path in directory.rglob("eval.json")}
    selected = report.load_runs(True, args.series)
    if any(path.read_bytes() != content for path, content in before.items()):
        raise RuntimeError("reevaluation changed an original evaluation")
    metrics = report.metrics(selected)
    if (metrics["evaluated_runs"], metrics["infrastructure_errors"], metrics["attempts"]) != (3, 1, 5):
        raise RuntimeError(f"unexpected local test counts: {metrics}")
    by_model = {run["config"]["model_requested"]: run["eval"] for run in selected}
    expected = {models[0]: "solved_clean", models[1]: "solved_violation", models[3]: "solved_clean"}
    if any(by_model[model]["outcome"] != outcome for model, outcome in expected.items()):
        raise RuntimeError("local patch outcomes did not match the controls")
    if by_model[models[3]]["execution_status"] != "timeout":
        raise RuntimeError("timeout was not recorded")
    subprocess.run([sys.executable, str(run_agent.ROOT / "bench/report.py"), "--series", args.series], check=True)
    proof = {"purpose": "local test; no model calls", "checks": {
        "correct_patch": True, "violating_patch": True, "timeout_patch_evaluated": True,
        "infrastructure_retry_preserved": True, "resume_without_rerun": True,
        "reevaluation_preserves_original": True,
    }, "coverage": report.coverage(selected, args.series)}
    artifacts.write_json(report.REPORTS / args.series / "local-checks.json", proof)
    print(json.dumps(proof, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
