#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
make_env() {
    local version="$1" env="$2" requirements="$3"
    uv venv --python "$version" "$env"
    uv pip sync --python "$env/bin/python" "$requirements"
}
make_env 3.12 .venv requirements.lock
make_env 3.12 .venv-flask tasks/t19_flask_json_list/requirements.lock
make_env 3.11 tasks/t23_ansible_gather_facts/.venv tasks/t23_ansible_gather_facts/requirements.lock
make_env 3.10.19 .venv/astropy tasks/t24_astropy_unit_cache/requirements.lock
# Django/Celery/SQLAlchemy use requirements files, not complete transitive locks.
for row in '3.10.19 .venv-django tasks/t26_django_sqlite_connection_timezone/test/requirements.txt' \
           '3.12 .venv-celery tasks/t33_celery_thread_warm_shutdown/test/requirements.txt' \
           '3.12 .venv-sqlalchemy tasks/t34_sqlalchemy_upsert_identity/test/requirements.txt'; do
    read -r version env requirements <<< "$row"
    uv venv --python "$version" "$env"
    uv pip install --python "$env/bin/python" -r "$requirements"
done
make_env 3.11 tasks/t28_ansible_display_owner/.venv tasks/t28_ansible_display_owner/requirements.lock
for variant in legacy target; do
    uv pip install --python .venv/bin/python --target "tasks/t25_ironic_retry_migration/test/deps/$variant" \
        -r "tasks/t25_ironic_retry_migration/test/$variant.txt"
done
npm ci
npm ci --prefix tasks/t21_eslint_language_options/test --ignore-scripts --legacy-peer-deps
npm ci --prefix tasks/t22_backstage_localized_dates/test --ignore-scripts
