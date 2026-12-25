import uuid
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Challenge(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    benchmark_version = models.CharField(max_length=80)
    closes_at = models.DateTimeField()
    active = models.BooleanField(default=True)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="participating_challenges", blank=True)
    reviewers = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="reviewing_challenges", blank=True)
    def __str__(self): return self.name

def artifact_path(instance, filename):
    return f"artifacts/{instance.id.hex}.zip"

class Submission(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", "Awaiting review"
        REVIEWED = "reviewed", "Reviewed"
        PUBLISHED = "published", "Published"
        REJECTED = "rejected", "Rejected"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    challenge = models.ForeignKey(Challenge,on_delete=models.PROTECT,related_name="submissions")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="submissions")
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True,max_length=2000)
    benchmark_version = models.CharField(max_length=80)
    artifact = models.FileField(upload_to=artifact_path)
    sha256 = models.CharField(max_length=64)
    size_bytes = models.PositiveIntegerField()
    state = models.CharField(max_length=12, choices=State.choices, default=State.PENDING)
    created_at = models.DateTimeField(default=timezone.now)
    class Meta:
        indexes = [models.Index(fields=["challenge","state","created_at"]),models.Index(fields=["owner","created_at"])]
        constraints = [models.UniqueConstraint(fields=["challenge","owner","sha256"],name="unique_challenge_owner_artifact")]
    def __str__(self): return self.title

class Evaluation(models.Model):
    submission = models.OneToOneField(Submission,on_delete=models.PROTECT,related_name="evaluation")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    accuracy = models.DecimalField(max_digits=6,decimal_places=3,validators=[MinValueValidator(0),MaxValueValidator(100)])
    latency_ms = models.DecimalField(max_digits=12,decimal_places=3,validators=[MinValueValidator(0)])
    memory_mb = models.DecimalField(max_digits=12,decimal_places=3,validators=[MinValueValidator(0)])
    provenance = models.CharField(max_length=200,help_text="Identifier of independent benchmark evidence")
    notes = models.TextField(max_length=2000)
    created_at = models.DateTimeField(default=timezone.now)
    published_at = models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints = [
          models.CheckConstraint(condition=models.Q(accuracy__gte=0,accuracy__lte=100),name="valid_accuracy"),
          models.CheckConstraint(condition=models.Q(latency_ms__gte=0,memory_mb__gte=0),name="valid_resource_metrics"),
        ]

class AuditEvent(models.Model):
    submission = models.ForeignKey(Submission,on_delete=models.PROTECT,related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    action = models.CharField(max_length=24)
    detail = models.CharField(max_length=240,blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    class Meta:
        ordering = ["created_at","pk"]

class EvaluationArchive(models.Model):
    """Immutable snapshot of a superseded evaluation; never part of ranking."""
    submission = models.ForeignKey(Submission,on_delete=models.PROTECT,related_name="archived_evaluations")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="+")
    withdrawn_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="+")
    accuracy = models.DecimalField(max_digits=6,decimal_places=3)
    latency_ms = models.DecimalField(max_digits=12,decimal_places=3)
    memory_mb = models.DecimalField(max_digits=12,decimal_places=3)
    provenance = models.CharField(max_length=200)
    notes = models.TextField(max_length=2000)
    evaluated_at = models.DateTimeField()
    published_at = models.DateTimeField(null=True)
    withdrawn_at = models.DateTimeField(default=timezone.now)
    reason = models.CharField(max_length=240)
