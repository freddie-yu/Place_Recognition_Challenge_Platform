"""Only for disposable, empty local TLS deployment in CI."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from challenge.models import Challenge
assert settings.ALLOWED_HOSTS == ["localhost"]
assert not settings.DEBUG and not settings.TEST
assert not Challenge.objects.exists() and not get_user_model().objects.exists()
U=get_user_model()
owner=U.objects.create_user("synthetic-owner",password="synthetic-only-strong-password")
reviewer=U.objects.create_user("synthetic-reviewer",password="synthetic-only-strong-password")
outsider=U.objects.create_user("synthetic-outsider",password="synthetic-only-strong-password")
c=Challenge.objects.create(name="Synthetic challenge",benchmark_version="benchmark-v1",closes_at=timezone.now()+timedelta(days=1))
c.members.add(owner); c.reviewers.add(reviewer)
print("Seeded disposable synthetic challenge",c.pk)
