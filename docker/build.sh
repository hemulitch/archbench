#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export ARCHBENCH_COMMIT=$(git rev-parse HEAD)
if [[ -n $(git status --porcelain) ]]; then export ARCHBENCH_DIRTY=true; else export ARCHBENCH_DIRTY=false; fi
mkdir -p runs reports
exec docker compose build "$@"
