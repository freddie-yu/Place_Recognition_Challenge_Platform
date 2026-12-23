# Controlled release runbook

## 0. Go/no-go (operator)
- Confirm venue, domain, data controller, permitted upload content, retention and benchmark owner. Provision a non-public staging host first with synthetic data. No real datasets or historical database.
- Review dependencies/SBOM and CI results; ensure no critical unresolved findings. Obtain approval for external evaluator workflow.
- Choose dedicated hostname, TLS cert and secure secret manager. Use encrypted volumes and encrypted off-host backups. Limit host SSH and administration. No open public DB port. Set Docker resource/disk limits based on measured load, not guessed capacity.

## 1. Single-host deployment template
Docker Compose provides a small single-host topology: TLS proxy -> Gunicorn -> PostgreSQL, persistent DB and private artifact volumes. Database TLS is deliberately disabled **only on the private Docker network**; external DB deployment should set verify-full and CA, remove local DB and override the compose setting. The database service account in this template owns its schema; use separate migration and restricted runtime roles for institutional deployment. Use exact digest-pinned audited base images before production promotion.

```sh
cp .env.example .env
# generate DJANGO_SECRET_KEY: python -c 'import secrets; print(secrets.token_urlsafe(64))'
# generate separate POSTGRES_PASSWORD; set domain, CSRF origins, restrict .env file permissions
# obtain real TLS cert, mount deploy/tls/fullchain.pem and privkey.pem; never commit keys
docker compose config --quiet
docker compose build
docker compose up -d db
docker compose run --rm web python manage.py migrate --noinput
docker compose run --rm web python manage.py check --deploy --fail-level WARNING
docker compose run --rm web python manage.py createsuperuser
docker compose up -d
```

HSTS applies to the host only; do not enable subdomain policy or browser preload without controlling all affected names. Django trusts forwarded TLS only behind this proxy; do not expose the Gunicorn port directly. Rotate secrets when compromised and invalidate sessions if needed. Restrict admin access via institutional VPN/network/SSO; no shared admin account. Provision participant/reviewer accounts individually; don't send passwords over ordinary email.

## 2. Smoke and operations
Use HTTPS, verify certificate, login/logout, forbidden host, CSRF, two participants and reviewer, private download hash, state transition and current-version rank. Record deployment URL (private if possible), commit, image digest, timestamp, environment and approver. Check /health/live/ and /health/ready/ separately. Alert on 5xx, readiness failures, request latency, disk capacity, DB connections, login abuse, backup failure and queue age; review logs without exposing research files. Monitor actual per-challenge counts and timing from AuditEvent; logs contain IDs and action but not artifacts or notes. Validate alerts with a staging fault injection.

## 3. Consistent backup / rollback
Pause write traffic (maintenance window); stop proxy/web before taking a coordinated DB dump and artifact snapshot. Never use volume removal as a rollback. Example database export (run on operator host, encrypted destination):
```sh
docker compose stop proxy web
docker compose exec -T db pg_dump -U challenge -d challenge -Fc > /secure-backup/challenge.dump
# snapshot artifact volume with approved filesystem tooling and record file hashes alongside dump
docker compose start web proxy
```
Capture config version and image digest separately, never plaintext secrets. Restore into a **separate test environment**, use pg_restore and artifact snapshot, then verify counts, submission hashes, reviewer state, and ranking. Record restoration duration and recovery point. Keep backup access minimal and delete according to approved retention rules. Roll back image only if migrations remain compatible; otherwise restore the matching coordinated snapshot after owner approval. Test restore prior to production release; disaster recovery time is unmeasured until rehearsed.

## 4. Launch gate
Owner signs off on acceptance protocol, DNS/TLS, deployment smoke, restore, security assessment, load/limits, user onboarding, retention, approvals, incident ownership and monitoring. Start with a small cohort; monitor and revise based on feedback. Do not claim full production until evidence exists.
