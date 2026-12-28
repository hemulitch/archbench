#!/usr/bin/env bash
set -euo pipefail
cd /opt/archbench
case "${1:-help}" in
    prepare) shift; exec .venv/bin/python bench/prepare.py "$@" ;;
    validate) shift; exec .venv/bin/python bench/validate.py --output runs/validation_report.json "$@" ;;
    selftest) shift; exec .venv/bin/python -m pytest bench/tests "$@" ;;
    agent) shift; exec .venv/bin/python bench/run_agent.py --agent opencode "$@" ;;
    report) shift; exec .venv/bin/python bench/report.py "$@" ;;
    help) printf '%s\n' 'Commands: prepare [task IDs], validate [task IDs], selftest, agent [options], report, bash' ;;
    *) exec "$@" ;;
esac
