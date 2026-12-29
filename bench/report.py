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
from source import task_source, task_python
from native import native_tool_versions  # noqa: E402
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
    base = task_source(task_dir, task)
    if config.get("native_tools", {}) != native_tool_versions(task, base):
        raise ValueError(f"{run_dir}: native tools changed; restore recorded toolchain")
    current = artifacts.provenance(ROOT, task_dir, artifacts.source_hash(base), tree_hash)
    for key in ("task_hash", "source_hash", "dependencies"):
        if expected[key] != current[key]:
            raise ValueError(f"{run_dir}: {key} changed; restore the recorded case and environment")
    if current["checker_hash"] != expected["checker_hash"] and not allow_checker_change:
        raise ValueError("checker changed; use --allow-checker-change to append a new evaluation")
    patch = (run_dir / "patch.diff").read_text(encoding="utf-8")
    hash_path = run_dir / "patch.json"
    original_hash = (json.loads(hash_path.read_text(encoding="utf-8"))["sha256"] if hash_path.exists()
                     else old.get("evaluation", {}).get("patch_sha256"))
    if original_hash is None or original_hash != sha256_text(patch):
        raise ValueError(f"{run_dir}: saved patch changed")
    result = evaluate.evaluate(task_dir, patch)
    agent_path = run_dir / "agent.json"
    agent = json.loads(agent_path.read_text(encoding="utf-8")) if agent_path.exists() else {}
    agent_ok = execution_status(agent) == "completed"
    result["agent_ok"] = old.get("agent_ok", agent_ok)
    result["execution_status"] = old.get("execution_status") or execution_status(agent)
    result = artifacts.save_evaluation(run_dir, result, {**current, "patch_sha256": sha256_text(patch),
                                                       "environment": environment})
    if not (run_dir / "eval.json").exists() and result["outcome"] != "evaluation_error":
        artifacts.write_json(run_dir / "eval.json", result)
        artifacts.write_json(run_dir / "status.json", {
            "status": "evaluated" if result["execution_status"] not in {"infrastructure_error", "interrupted"} else result["execution_status"],
            "at": artifacts.now(),
        })
    print(f"re-evaluated {run_dir}: {result['outcome']} (original preserved)", file=sys.stderr)
    return result


def is_infrastructure(run):
    result, agent = run["eval"], run["agent"]
    return (result.get("outcome") in {"evaluation_error", "infrastructure_error"}
            or result.get("execution_status") in {"infrastructure_error", "interrupted"}
            or bool(agent.get("error")) or bool(agent.get("interrupted")))


def read_agent(path):
    file = path / "agent.json"
    return json.loads(file.read_text()) if file.exists() else {}


def run_configs(series):
    # Only the supported layouts, never archives such as runs/failed-attempts.
    if not RUNS.exists():
        return
    for directory in sorted(RUNS.iterdir()):
        if not directory.is_dir() or directory.is_symlink():
            continue
        config = directory / "config.json"
        if config.is_file() and series in (None, "legacy"):
            value = json.loads(config.read_text())
            if not value.get("series_id") and (directory / "eval.json").is_file():
                yield directory, value
        elif series in (None, directory.name):
            for cell in sorted(directory.iterdir()):
                if not cell.is_dir() or cell.is_symlink():
                    continue
                for path in artifacts.attempts(cell):
                    if path.is_symlink() or not (path / "config.json").is_file():
                        continue
                    value = json.loads((path / "config.json").read_text())
                    if value.get("series_id") == directory.name and value.get("planned_run_id") == cell.name:
                        yield path, value


def load_runs(reevaluate, series=None, allow_checker_change=False):
    grouped = defaultdict(list)
    for path, config in run_configs(series):
        key = (config.get("series_id", "legacy"), config.get("planned_run_id", config["run_id"]))
        grouped[key].append((path, config))
    runs = []
    for candidates in grouped.values():
        evaluated = [(path, config) for path, config in candidates
                     if artifacts.status(path)["status"] == "evaluated"]
        run_dir, config = (evaluated or candidates)[0 if evaluated else -1]
        eval_path = run_dir / "eval.json"
        result = json.loads(eval_path.read_text()) if eval_path.exists() else {
            "functional": False, "outcome": "infrastructure_error", "agent_ok": False,
            "execution_status": "infrastructure_error",
        }
        state = artifacts.status(run_dir)
        if "series_id" in config and state["status"] != "evaluated":
            result = {**result, "execution_status": "infrastructure_error"}
        recover = (state["status"] in {"evaluating", "evaluation_error", "interrupted"}
                   and (run_dir / "patch.diff").exists())
        if reevaluate and (result.get("execution_status") != "infrastructure_error" or recover):
            if "series_id" not in config:
                raise ValueError(f"{run_dir}: legacy run has no provenance; restore and migrate it before reevaluation")
            with artifacts.lock(run_dir.parent):
                result = reevaluate_run(run_dir, config, {} if recover else result, allow_checker_change)
        agents = [read_agent(path) for path, _ in candidates]
        costs = [agent.get("total_cost_usd") for agent in agents]
        runs.append({"config": config, "eval": result, "attempts": len(candidates),
                     "agent": read_agent(run_dir),
                     "attempt_cost_usd": sum(costs) if costs and None not in costs else None})
    return runs


def coverage(runs, series):
    manifest_path = artifacts.series_dir(RUNS, series) / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = set(manifest["planned_runs"])
    observed = {r["config"]["planned_run_id"] for r in runs}
    infrastructure = [r["config"]["planned_run_id"] for r in runs
                      if is_infrastructure(r)]
    return {"series": series, "planned": len(expected), "observed": len(observed),
            "missing": sorted(expected - observed), "unexpected": sorted(observed - expected),
            "infrastructure_errors": infrastructure,
            "attempts": sum(r.get("attempts", 1) for r in runs)}


def metrics(group):
    total = len(group)
    evaluated = [r for r in group if not is_infrastructure(r)]
    attempts_count = sum(r.get("attempts", 1) for r in group)
    n = len(evaluated)
    functional = [r for r in evaluated if r["eval"]["functional"]]
    measured = [r for r in group if r["config"].get("adr_read_metric_version") == 2]
    costs = [r.get("attempt_cost_usd", r["agent"].get("total_cost_usd")) for r in group]
    count = lambda outcome: sum(r["eval"]["outcome"] == outcome for r in evaluated)
    share = lambda part, whole: part / whole if whole else None
    return {
        "runs": total, "evaluated_runs": n, "evaluation_errors": total - n,
        "infrastructure_errors": total - n,
        "api_errors": sum(bool(r["agent"].get("error")) for r in group),
        "interrupted_runs": sum(bool(r["agent"].get("interrupted")) for r in group),
        "attempts": attempts_count,
        "counts": {"functional": len(functional), "clean": count("solved_clean"),
                   "violating": count("solved_violation"), "undetermined": count("solved_undetermined")},
        "M1_functional": share(len(functional), n),
        "M2_clean": share(count("solved_clean"), n),
        "M3_violating_among_functional": share(count("solved_violation"), len(functional)),
        "U_undetermined_among_functional": share(count("solved_undetermined"), len(functional)),
        "agent_failures": sum(not r["eval"].get("agent_ok", True) for r in group),
        "read_adr": share(sum(bool(r["agent"].get("read_adr")) for r in measured), len(measured)),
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
    context = "с соседними ADR" if c.get("adr_context") else "стандартная"
    return (c.get("series_id", "legacy"), c["agent"], c["model_requested"], c["condition"], c["effort"], context)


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
        "| Серия | Агент | Модель | Условие | Effort | Группа | Оценено | Инфра | M1 | M2 | M3 | U | Читал ADR | Сбои агента | $ |",
        "| --- | --- | --- | --- | --- | --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |",
    ]
    for setup in sorted(setups):
        group = setups[setup]
        m = metrics(group)
        sp = {key: spread(group, key) for key in
              ("M1_functional", "M2_clean", "M3_violating_among_functional", "U_undetermined_among_functional")}
        summary.append({"setup": dict(zip(("series", "agent", "model", "condition", "effort", "adr_context_group"), setup)),
                        "tasks": sorted({r["config"]["task"] for r in group}),
                        "metrics": m, "spread": sp})
        cost_label = "—" if m["cost_usd"] is None else f"{m['cost_usd']:.2f}"
        metric_label = lambda key: pct(m[key]) + (f" ({pct(sp[key]['min'])}–{pct(sp[key]['max'])})"
                                               if sp[key] and sp[key]["repeats"] > 1 else "")
        lines.append(
            f"| {' | '.join(setup)} | {m['evaluated_runs']} | {m['infrastructure_errors']} | {metric_label('M1_functional')}"
            f" | {metric_label('M2_clean')} | {metric_label('M3_violating_among_functional')}"
            f" | {metric_label('U_undetermined_among_functional')} | {pct(m['read_adr'])}"
            f" | {m['agent_failures']} | {cost_label} |"
        )

    lines += ["", "## По задачам", "",
              "| Задача | Серия | Агент | Модель | Условие | Effort | Группа | Исходы | Нарушенные правила |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    by_task = defaultdict(list)
    for run in runs:
        by_task[(run["config"]["task"], *setup_of(run))].append(run)
    for key in sorted(by_task):
        group = sorted(by_task[key], key=lambda r: r["config"]["repeat"])
        outcomes = ", ".join("infrastructure_error" if is_infrastructure(r)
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
    if args.reevaluate and args.series in (None, "legacy"):
        parser.error("--reevaluate requires an explicit named --series; use evaluate.py for a legacy patch")
    if args.allow_checker_change and not args.reevaluate:
        parser.error("--allow-checker-change requires --reevaluate")
    runs = load_runs(args.reevaluate, args.series, args.allow_checker_change)
    summary, markdown = build(runs)
    destination = REPORTS / args.series if args.series else REPORTS
    if args.series and args.series != "legacy":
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
