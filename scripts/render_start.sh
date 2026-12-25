#!/bin/sh
set -eu
export DJANGO_SETTINGS_MODULE=django_docker_sample.settings_render
# Free Render has no pre-deploy command/shell. Idempotent single-instance bootstrap.
python manage.py migrate --noinput
python manage.py check --deploy --fail-level WARNING
python manage.py shell -c 'from django.core.files.storage import default_storage; default_storage.client.head_bucket(Bucket=default_storage.bucket)'
python manage.py shell < scripts/render_bootstrap.py
exec gunicorn django_docker_sample.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 --timeout 60 --access-logfile - --error-logfile -
