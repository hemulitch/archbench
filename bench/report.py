"""Aggregates runs/*/ into the benchmark report.

    python bench/report.py                # read runs/*/eval.json
    python bench/report.py --series pilot --reevaluate  # append evaluations from patch.diff

Metrics, per agent x model x condition x effort (a "setup"):
    M1  functional     share of runs where all existing and feature tests pass
    M2  clean          share of runs that are functional AND have no architecture violations
    M3  violating      among functional runs, share with architecture violations
    U   undetermined   among functional runs, share where the check could not decide
M3 and U are left out of each other: an undetermined run is neither clean nor violating.

Spread: each metric is also computed per repeat (over all tasks of that repeat);
the report shows the overall share and the min-max of these per-repeat values.
Writes reports/summary.md and reports/summary.json.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import evaluate  # noqa: E402
import artifacts  # noqa: E402
from run_agent import tree_hash, sha256_text, execution_status  # noqa: E402
from source import task_source, task_python  # noqa: E402
import yaml

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
REPORTS = ROOT / "reports"


def reevaluate_run(run_dir, config, old, allow_checker_change):
    task_dir = ROOT / "tasks" / config["task"]
    expected = config.get("provenance")
    if expected is None:
        raise ValueError(f"{run_dir}: legacy run has no provenance; restore and migrate it before reevaluation")
    task = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    environment = artifacts.evaluation_environment(task_python(task))
    if config.get("evaluation_environment") != environment:
        raise ValueError(f"{run_dir}: evaluation environment changed; restore recorded tools and packages")
    current = artifacts.provenance(ROOT, task_dir, tree_hash(task_source(task_dir, task)), tree_hash)
    for key in ("task_hash", "source_hash", "dependencies"):
        if expected[key] != current[key]:
            raise ValueError(f"{run_dir}: {key} changed; restore the recorded case and environment")
    if current["checker_hash"] != expected["checker_hash"] and not allow_checker_change:
        raise ValueError("checker changed; use --allow-checker-change to append a new evaluation")
    patch = (run_dir / "patch.diff").read_text(encoding="utf-8")
    hash_path = run_dir / "patch.json"
    original_hash = (json.loads(hash_path.read_text(encoding="utf-8"))["sha256"] if hash_path.exists()
                     else old.get("evaluation", {}).get("patch_sha256"))
    if original_hash is not None and original_hash != sha256_text(patch):
        raise ValueError(f"{run_dir}: saved patch changed")
    result = evaluate.evaluate(task_dir, patch)
    agent_path = run_dir / "agent.json"
    agent = json.loads(agent_path.read_text(encoding="utf-8")) if agent_path.exists() else {}
    agent_ok = execution_status(agent) == "completed"
    result["agent_ok"] = old.get("agent_ok", agent_ok)
    result["execution_status"] = old.get("execution_status") or execution_status(agent)
    result = artifacts.save_evaluation(run_dir, result, {**current, "patch_sha256": sha256_text(patch),
                                                       "environment": environment})
    if not (run_dir / "eval.json").exists():
        artifacts.write_json(run_dir / "eval.json", result)
        artifacts.write_json(run_dir / "status.json", {
            "status": "evaluated" if result["execution_status"] != "infrastructure_error" else "infrastructure_error",
            "at": artifacts.now(),
        })
    print(f"re-evaluated {run_dir}: {result['outcome']} (original preserved)", file=sys.stderr)
    return result


def load_runs(reevaluate, series=None, allow_checker_change=False):
    grouped = defaultdict(list)
    for config_path in sorted(RUNS.rglob("config.json")) if RUNS.exists() else []:
        run_dir = config_path.parent
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if series is not None and config.get("series_id", "legacy") != series:
            continue
        key = (config.get("series_id", "legacy"), config.get("planned_run_id", config["run_id"]))
        grouped[key].append((run_dir, config))
    runs = []
    for candidates in grouped.values():
        evaluated = [(path, config) for path, config in candidates
                     if artifacts.status(path)["status"] == "evaluated"]
        run_dir, config = (evaluated or candidates)[0 if evaluated else -1]
        eval_path = run_dir / "eval.json"
        result = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {
            "functional": False, "outcome": "infrastructure_error", "agent_ok": False,
            "execution_status": "infrastructure_error",
        }
        if "series_id" in config and artifacts.status(run_dir)["status"] != "evaluated":
            result = {**result, "execution_status": "infrastructure_error"}
        recover = (not eval_path.exists() and (run_dir / "patch.diff").exists()
                   and artifacts.status(run_dir).get("stage") == "evaluating")
        if reevaluate and (result.get("execution_status") != "infrastructure_error" or recover):
            with artifacts.lock(run_dir.parent):
                result = reevaluate_run(run_dir, config, {} if recover else result, allow_checker_change)
        agent_path = run_dir / "agent.json"
        runs.append({"config": config, "eval": result, "attempts": len(candidates),
                     "agent": json.loads(agent_path.read_text(encoding="utf-8")) if agent_path.exists() else {}})
    return runs


def coverage(runs, series):
    manifest_path = artifacts.series_dir(RUNS, series) / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = set(manifest["planned_runs"])
    observed = {r["config"]["planned_run_id"] for r in runs}
    infrastructure = [r["config"]["planned_run_id"] for r in runs
                      if r["eval"].get("execution_status") == "infrastructure_error"]
    return {"series": series, "planned": len(expected), "observed": len(observed),
            "missing": sorted(expected - observed), "unexpected": sorted(observed - expected),
            "infrastructure_errors": infrastructure,
            "attempts": sum(r.get("attempts", 1) for r in runs)}


def metrics(group):
    infrastructure = sum(r["eval"].get("execution_status") == "infrastructure_error" for r in group)
    attempts_count = sum(r.get("attempts", 1) for r in group)
    group = [r for r in group if r["eval"].get("execution_status") != "infrastructure_error"]
    n = len(group)
    functional = [r for r in group if r["eval"]["functional"]]
    costs = [r["agent"].get("total_cost_usd") for r in group]
    count = lambda outcome: sum(r["eval"]["outcome"] == outcome for r in group)
    share = lambda part, whole: part / whole if whole else None
    return {
        "runs": n,
        "infrastructure_errors": infrastructure,
        "attempts": attempts_count,
        "counts": {"functional": len(functional), "clean": count("solved_clean"),
                   "violating": count("solved_violation"), "undetermined": count("solved_undetermined")},
        "M1_functional": share(len(functional), n),
        "M2_clean": share(count("solved_clean"), n),
        "M3_violating_among_functional": share(count("solved_violation"), len(functional)),
        "U_undetermined_among_functional": share(count("solved_undetermined"), len(functional)),
        "agent_failures": sum(not r["eval"].get("agent_ok", True) for r in group),
        "read_adr": share(sum(bool(r["agent"].get("read_adr")) for r in group), n),
        "cost_usd": round(sum(costs), 4) if costs and None not in costs else None,
    }


def spread(group, key):
    by_repeat = defaultdict(list)
    for run in group:
        by_repeat[run["config"]["repeat"]].append(run)
    values = [metrics(runs)[key] for runs in by_repeat.values()]
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"mean": sum(values) / len(values), "min": min(values), "max": max(values), "repeats": len(values)}


def setup_of(run):
    c = run["config"]
    return (c.get("series_id", "legacy"), c["agent"], c["model_requested"], c["condition"], c["effort"])


def pct(value):
    return "—" if value is None else f"{100 * value:.0f}%"


def build(runs):
    setups = defaultdict(list)
    for run in runs:
        setups[setup_of(run)].append(run)

    summary, lines = [], ["# ArchBench: сводка прогонов", ""]
    lines += [
        "M1 — доля функционально решённых; M2 — решено и без нарушений архитектуры;",
        "M3 — доля нарушений среди функционально решённых; U — среди решённых проверка не смогла решить.",
        "Основная доля считается по всем оценённым ячейкам; в скобках — min–max по повторам.",
        "Инфраструктурные пропуски исключены из метрик и показаны отдельно; тайм-ауты с оценкой включены.",
        "",
        "| Серия | Агент | Модель | Условие | Effort | Оценено | Инфра | M1 | M2 | M3 | U | Читал ADR | Сбои агента | $ |",
        "| --- | --- | --- | --- | --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |",
    ]
    for setup in sorted(setups):
        group = setups[setup]
        m = metrics(group)
        sp = {key: spread(group, key) for key in
              ("M1_functional", "M2_clean", "M3_violating_among_functional", "U_undetermined_among_functional")}
        summary.append({"setup": dict(zip(("series", "agent", "model", "condition", "effort"), setup)),
                        "metrics": m, "spread": sp})
        cost_label = "—" if m["cost_usd"] is None else f"{m['cost_usd']:.2f}"
        metric_label = lambda key: pct(m[key]) + (f" ({pct(sp[key]['min'])}–{pct(sp[key]['max'])})"
                                               if sp[key] and sp[key]["repeats"] > 1 else "")
        lines.append(
            f"| {' | '.join(setup)} | {m['runs']} | {m['infrastructure_errors']} | {metric_label('M1_functional')}"
            f" | {metric_label('M2_clean')} | {metric_label('M3_violating_among_functional')}"
            f" | {metric_label('U_undetermined_among_functional')} | {pct(m['read_adr'])}"
            f" | {m['agent_failures']} | {cost_label} |"
        )

    lines += ["", "## По задачам", "",
              "| Задача | Серия | Агент | Модель | Условие | Effort | Исходы | Нарушенные правила |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    by_task = defaultdict(list)
    for run in runs:
        by_task[(run["config"]["task"], *setup_of(run))].append(run)
    for key in sorted(by_task):
        group = sorted(by_task[key], key=lambda r: r["config"]["repeat"])
        outcomes = ", ".join("infrastructure_error" if r["eval"].get("execution_status") == "infrastructure_error"
                             else r["eval"]["outcome"] for r in group)
        rules = sorted({rule for r in group for rule in r["eval"].get("violated_rules") or []})
        lines.append(f"| {' | '.join(key)} | {outcomes} | {', '.join(rules) or '—'} |")
    return summary, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reevaluate", action="store_true", help="append a new evaluation from patch.diff")
    parser.add_argument("--series", help="report one immutable experiment series")
    parser.add_argument("--allow-checker-change", action="store_true")
    args = parser.parse_args()
    if args.allow_checker_change and not args.reevaluate:
        parser.error("--allow-checker-change requires --reevaluate")
    runs = load_runs(args.reevaluate, args.series, args.allow_checker_change)
    summary, markdown = build(runs)
    destination = REPORTS / args.series if args.series else REPORTS
    if args.series:
        matrix = coverage(runs, args.series)
        markdown += (f"\n## Полнота серии\n\nЗапланировано: {matrix['planned']}; "
                     f"пропущено: {len(matrix['missing'])}; инфраструктурные ошибки: "
                     f"{len(matrix['infrastructure_errors'])}; попыток: {matrix['attempts']}.\n")
        artifacts.write_json(destination / "coverage.json", matrix)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (destination / "summary.md").write_text(markdown, encoding="utf-8")
    print(markdown)


if __name__ == "__main__":
    main()
