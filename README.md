# Place Recognition Challenge Platform — controlled release candidate

A research competition workspace for authorized participants and benchmark reviewers.
**Release candidate, not a claim of institutional production adoption.** The original 2021 prototype is preserved on master at [0569960](https://github.com/freddie-yu/Place_Recognition_Challenge_Platform/tree/056996038185325b7545ed1fc5fa48440a8dd219). This branch replaces its insecure development path with Django 5.2 LTS, PostgreSQL and a same-origin, responsive interface. The legacy React dashboard, dormant apps, development database and tracked virtual environment are not shipped. No historic data is imported.

## Core workflow

1. Organizer creates accounts and a challenge, sets its benchmark version and deadline, and assigns participants/reviewers in Django Admin.
2. Participant signs in, uploads a ZIP (10 MiB max) and receives a private submission with SHA-256 and immutable ownership/version.
3. An assigned reviewer records independent benchmark evidence and metrics, or rejects with a reason. Self-review is blocked.
4. Reviewer explicitly publishes the result; only published results for the current benchmark appear on the scoped leaderboard and JSON API. Audit history records transitions. A reviewer can withdraw incorrect evidence, preserve its prior metrics, and submit a replacement review before republishing.

The web service **never extracts or executes uploaded code**. Benchmarking must run in an authorized external isolated environment; supplied evidence is reviewer-attested, not independently verified by this application. A real untrusted-code execution service is a separate deployment/security project. No supplied database or real accounts are used.

## Run locally (development only)

```sh
python -m venv .venv
# activate .venv/bin/activate (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
# Bash; for Windows use $env:DJANGO_DEBUG="1" etc.
export DJANGO_DEBUG=1 DB_ENGINE=sqlite
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Open /admin/ to create users/challenge and assign roles; open / to sign in as a participant. SQLite is explicit development only. The real release requires PostgreSQL, a secret, explicit hosts and HTTPS.

## Release / verification

- [Release and operational runbook](docs/production/RUNBOOK.md)
- [FDE competency and acceptance matrix](docs/production/FDE_EVIDENCE.md)
- [Baseline audit and remaining risks](docs/production/AUDIT.md)
- [Synthetic acceptance protocol](docs/production/ACCEPTANCE.md)

Run locally with `DJANGO_TEST=1 DB_ENGINE=sqlite` for rapid checks: collectstatic, then `python manage.py test challenge`. CI uses PostgreSQL, runs the database migration and browser acceptance, deployment checks, dependency audit and runs a disposable HTTPS Compose stack and coordinated restore smoke. A green CI run is technical evidence only, not business acceptance.

## API

Session-authenticated, CSRF-protected workflow uses browser forms. Read-only JSON leaderboard:
`GET /api/challenges/<id>/leaderboard/`. Access is scoped to assigned members/reviewers. Health endpoints: `/health/live/`, `/health/ready/`. The unsafe legacy anonymous /api/myapi/ interface is intentionally retired.
