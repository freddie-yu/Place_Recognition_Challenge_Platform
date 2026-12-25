"""HTTP S3 protocol simulation with real PostgreSQL, not a live Neon test."""
import hashlib
import os
import tempfile
from pathlib import Path
from unittest import skipUnless
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings, Client
from django.urls import reverse
from django.utils import timezone
from challenge.cloud_storage import PrivateS3Storage
from challenge.models import Challenge, Submission
from challenge.tests import artifact

@skipUnless(os.getenv("CI_S3_HTTP") == "1", "disposable HTTP simulator job")
class S3WorkflowHTTPTests(TestCase):
    def test_submission_survives_new_storage_instance_without_local_artifacts(self):
        from moto.server import ThreadedMotoServer
        server=ThreadedMotoServer(ip_address="127.0.0.1",port=0,verbose=False)
        server.start()
        self.addCleanup(server.stop)
        host,port=server.get_host_and_port()
        with tempfile.TemporaryDirectory() as local:
            with override_settings(ARTIFACT_S3_ENDPOINT=f"http://{host}:{port}",
                ARTIFACT_S3_REGION="us-east-1", ARTIFACT_S3_BUCKET="synthetic-private",
                ARTIFACT_S3_ACCESS_KEY="ci-only", ARTIFACT_S3_SECRET_KEY="ci-only",
                STORAGES={"default":{"BACKEND":"challenge.cloud_storage.PrivateS3Storage"},
                    "staticfiles":{"BACKEND":"django.contrib.staticfiles.storage.StaticFilesStorage"}},
                MEDIA_ROOT=local):
                storage=PrivateS3Storage()
                storage.client.create_bucket(Bucket=storage.bucket)
                U=get_user_model()
                owner=U.objects.create_user("synthetic-owner")
                other=U.objects.create_user("synthetic-outsider")
                reviewer=U.objects.create_user("synthetic-reviewer")
                challenge=Challenge.objects.create(name="S3 synthetic",benchmark_version="v1",
                    closes_at=timezone.now()+timedelta(days=1))
                challenge.members.add(owner,other); challenge.reviewers.add(reviewer)
                client=Client(); client.force_login(owner)
                upload=artifact("synthetic cloud file")
                expected=hashlib.sha256(upload.read()).hexdigest(); upload.seek(0)
                self.assertEqual(client.post(reverse("submit",args=[challenge.pk]),{"title":"S3 fixture","artifact":upload}).status_code,302)
                s=Submission.objects.get()
                self.assertEqual(s.sha256,expected)
                self.assertEqual(list(Path(local).rglob("*.zip")),[])
                fresh=PrivateS3Storage()
                with fresh.open(s.artifact.name) as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(),expected)
                client.force_login(other)
                self.assertEqual(client.get(reverse("download",args=[s.pk])).status_code,404)
                client.force_login(reviewer)
                self.assertEqual(client.post(reverse("decision",args=[s.pk,"review"]),{
                    "accuracy":"91.5","latency_ms":"23","memory_mb":"8","provenance":"ci-synthetic","notes":"synthetic independent evidence"}).status_code,302)
                self.assertEqual(client.post(reverse("decision",args=[s.pk,"publish"])).status_code,302)
                client.force_login(owner)
                result=client.get(reverse("download",args=[s.pk]))
                self.assertEqual(hashlib.sha256(b"".join(result.streaming_content)).hexdigest(),expected)
                self.assertEqual(client.get(reverse("leaderboard_api",args=[challenge.pk])).json()["results"][0]["accuracy"],"91.500")
