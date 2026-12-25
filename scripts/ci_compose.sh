#!/usr/bin/env bash
set -euo pipefail
# Only for disposable CI checkout. Writes local ignored secrets/cert.
[[ "${CI:-}" == true ]] || { echo 'CI only'; exit 1; }
test ! -e .env
# A random loopback-only port avoids runner port conflicts.
export HTTPS_PORT_MAPPING=127.0.0.1::443
# GitHub job-level Postgres test settings must not override the isolated fixture.
unset DJANGO_TEST DJANGO_DEBUG DJANGO_SECRET_KEY DJANGO_ALLOWED_HOSTS CSRF_TRUSTED_ORIGINS POSTGRES_PASSWORD POSTGRES_HOST POSTGRES_PORT POSTGRES_DB POSTGRES_USER POSTGRES_SSLMODE
mkdir -p deploy/tls
python - <<'PY'
import secrets
from pathlib import Path
Path(".env").write_text("DJANGO_SECRET_KEY="+secrets.token_urlsafe(64)+"\nDJANGO_ALLOWED_HOSTS=localhost\nCSRF_TRUSTED_ORIGINS=https://localhost\nPOSTGRES_PASSWORD="+secrets.token_urlsafe(32)+"\n")
PY
chmod 600 .env
openssl req -x509 -nodes -newkey rsa:2048 -days 1 -subj /CN=localhost -addext subjectAltName=DNS:localhost -keyout deploy/tls/privkey.pem -out deploy/tls/fullchain.pem >/dev/null 2>&1
cleanup(){ docker compose logs --tail=80 || true; docker compose down -v || true; rm -f .env deploy/tls/privkey.pem deploy/tls/fullchain.pem; }
trap cleanup EXIT
docker compose up -d db
docker compose run --rm web python manage.py migrate --noinput
docker compose run --rm web python manage.py check --deploy --fail-level WARNING
docker compose run --rm -T web python manage.py shell < scripts/seed_ci.py
docker compose up -d
mapped=$(docker compose port proxy 443)
export CI_HTTPS_BASE_URL="https://localhost:${mapped##*:}"
for i in {1..30}; do if curl -fsS --cacert deploy/tls/fullchain.pem "$CI_HTTPS_BASE_URL/health/ready/"; then break; fi; sleep 2; done
curl -fsS --cacert deploy/tls/fullchain.pem "$CI_HTTPS_BASE_URL/health/ready/" | grep -q ready
python scripts/production_smoke.py
# Pause external writes and rehearse coordinated restore on isolated synthetic DB/path.
docker compose stop proxy
docker compose exec -T db pg_dump -U challenge -d challenge -Fc > /tmp/challenge-ci.dump
docker compose exec -T db createdb -U challenge challenge_restore
docker compose exec -T db pg_restore -U challenge -d challenge_restore < /tmp/challenge-ci.dump
docker compose exec -T db psql -U challenge -d challenge_restore -Atc "select count(*) from challenge_submission where state='published'" | grep -qx 1
docker compose exec -T db psql -U challenge -d challenge_restore -Atc "select count(*) from challenge_auditevent" | grep -qx 3
docker compose exec -T web tar -C /private-media -cf - . > /tmp/challenge-ci-media.tar
mkdir -p /tmp/challenge-ci-restored-media
tar -xf /tmp/challenge-ci-media.tar -C /tmp/challenge-ci-restored-media
expected=$(docker compose exec -T db psql -U challenge -d challenge_restore -Atc "select sha256 from challenge_submission")
actual=$(find /tmp/challenge-ci-restored-media/artifacts -type f -exec sha256sum {} \; | awk '{print $1}')
[[ "$expected" == "$actual" ]]
echo "Synthetic PostgreSQL and artifact backup/restore verified."
