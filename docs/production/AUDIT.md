# Production readiness audit

Baseline inspected: master 056996038185325b7545ed1fc5fa48440a8dd219. No historic database, credentials or private participant records were opened; no historic production deployment was evidenced by repository code.

| Gap | Release remediation | Residual / owner |
|---|---|---|
| Django 3.0.2 stale; incomplete dependencies; legacy MySQL config and active SQLite | Django 5.2 LTS pinned deps, PostgreSQL default, explicit dev SQLite only | CI PostgreSQL and dependency audit must pass before go-live |
| DEBUG, wildcard hosts, committed secret and hardcoded DB password, open CORS | Secret/host fail closed, HTTPS, secure cookies/CSRF, same-origin; proxy limits | rotate any previously used credentials; verify host TLS, no trusted header injection |
| Dormant auth, custom legacy plaintext password field, anonymous submissions/client-provided scores | Django password hashing/session auth; organizer provisioning; challenge-scoped roles; reviewer-only metrics | identity lifecycle, SSO/MFA and incident revocation policy with institution |
| Arbitrary file upload and public references | size/signature and central-directory metadata restrictions, private files, opaque ZIP, SHA-256, owner/reviewer access, no execution | host proxy/body limits; approved malware scanning and external isolation before downloading real code; no claims of safe ZIP contents |
| Mock dashboard, no controlled evaluation state or evidence | authenticated functional UI; reviewed/published/rejected states, independently entered evidence, audited withdrawal/re-evaluation and deterministic rankings | benchmark definitions, trusted external evaluator, correction policy and retention workflow to be agreed |
| No verified test or release flow | integration suite, CI PostgreSQL, browser scenario, Docker/Gunicorn, HTTPS reverse proxy | observed CI results, deployment smoke, backup restore, load and security verification needed |
| Thousands of committed venv files and SQLite db32 | removed from candidate branch and ignored; Docker copies only clean app | historical blobs remain on public master/history; assess data ownership/credential rotation; any history/privacy changes need separate approval |
| No observed customer discovery or usage metrics | pilot protocol and FDE matrix | actual interviews, signed acceptance, usage data and post-launch change |

## Deliberate scope

This is a **controlled research workflow** release candidate for known participants and reviewers, not a public self-service competition or a multi-institution SaaS. No untrusted Docker execution on the app host, no auto-scoring or fabricated benchmarking. A human-recorded external result isn't cryptographic proof of a benchmark's execution. Do not use for restricted data until the institution approves terms, roles and retention. The release starts a clean schema; never automatically migrate or expose the legacy database. If legacy migration is needed, design a reviewed data mapping, password reset and retention plan; use a sanitized copy in staging. Do not treat an original project from years ago as proof of current live production.

## Security boundary

Use one benchmark version per challenge; admin cannot change it once submissions exist. Access is limited to explicitly assigned users. Activity events record application transitions but aren't tamper-proof against DB admins. The per-challenge quota and uniqueness protect common duplicates, not all denial-of-service. Nginx limits requests by source IP; shared networks may need tuning. Real deployment requires scoped administrative permissions, backups, TLS renewal, abuse/incident monitoring and institution-specific privacy sign-off. Object storage, multi-instance shared media, automated evaluator, SSO and HA are not part of this candidate.
