"""Explicitly approved production-only pilot bootstrap; no runtime schema changes."""
import os
import sys
from pathlib import Path
from datetime import timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if os.environ.get("VERCEL_ENV") != "production" or os.environ.get("PILOT_BOOTSTRAP") != "1":
    raise RuntimeError("Bootstrap is restricted to the approved synthetic pilot production build.")
os.environ["DJANGO_SETTINGS_MODULE"] = "django_docker_sample.settings_vercel"
os.environ["PILOT_MIGRATING"] = "1"
import django
django.setup()
from django.core.management import call_command
from django.core.files.storage import default_storage
from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from challenge.models import Challenge

call_command("check", deploy=True, fail_level="WARNING")
default_storage.client.head_bucket(Bucket=default_storage.bucket)
call_command("migrate", interactive=False)
# Idempotent first-admin and synthetic principals. Never reset existing passwords.
with transaction.atomic():
    import runpy
    runpy.run_path(str(Path(__file__).with_name("render_bootstrap.py")))
    U = get_user_model()
    password = os.environ.get("PILOT_DEMO_PASSWORD", "")
    users = {}
    for role in ("owner","reviewer","outsider"):
        name = "synthetic-" + role
        user = U.objects.filter(username=name).first()
        if user is None:
            validate_password(password, U(username=name))
            if len(password) < 24:
                raise RuntimeError("Strong PILOT_DEMO_PASSWORD required for synthetic accounts.")
            user = U.objects.create_user(username=name, password=password)
        elif not user.is_active or user.is_staff or user.is_superuser:
            raise RuntimeError("Unexpected synthetic user permissions.")
        users[role] = user
    c, created = Challenge.objects.get_or_create(name="Synthetic research workflow pilot",
        defaults={"benchmark_version":"synthetic-v1","closes_at":timezone.now()+timedelta(days=90)})
    if created:
        c.members.add(users["owner"])
        c.reviewers.add(users["reviewer"])
    elif not c.members.filter(pk=users["owner"].pk).exists() or not c.reviewers.filter(pk=users["reviewer"].pk).exists():
        raise RuntimeError("Synthetic challenge membership has changed; manual review required.")
print("Synthetic pilot schema, private bucket access and distinct account bootstrap verified.")
