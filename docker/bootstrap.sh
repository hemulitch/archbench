#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash docker/build.sh
docker compose run --rm bench prepare
docker compose run --rm bench selftest
if [[ ${1:-} == --validate ]]; then
    docker compose run --rm bench validate
fi
