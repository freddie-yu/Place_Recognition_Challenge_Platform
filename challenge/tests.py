import hashlib, io, tempfile, zipfile
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from .models import Challenge, Submission, Evaluation, AuditEvent

def artifact(label="synthetic"):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z: z.writestr("README.txt",label)
    return SimpleUploadedFile("test.zip",b.getvalue())
class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model()
        cls.owner=U.objects.create_user("researcher",password="long-example-only-password")
        cls.other=U.objects.create_user("other",password="long-example-only-password")
        cls.reviewer=U.objects.create_user("reviewer",password="long-example-only-password")
        cls.outside=U.objects.create_user("unassigned",password="long-example-only-password")
        cls.c=Challenge.objects.create(name="Synthetic research challenge",benchmark_version="dataset-v1",closes_at=timezone.now()+timedelta(days=2))
        cls.c.members.add(cls.owner,cls.other,cls.reviewer); cls.c.reviewers.add(cls.reviewer)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.settings_override=override_settings(MEDIA_ROOT=self.tmp.name)
        self.settings_override.enable(); self.addCleanup(self.settings_override.disable)
    def upload(self,who=None,f=None,extra=None):
        self.client.force_login(who or self.owner)
        return self.client.post(reverse("submit",args=[self.c.pk]),{"title":"Algorithm A","description":"synthetic","artifact":f or artifact(),**(extra or {})})
    def submission(self):
        self.assertEqual(self.upload().status_code,302)
        return Submission.objects.get()
    def act(self,s,action,data=None,who=None):
        self.client.force_login(who or self.reviewer)
        return self.client.post(reverse("decision",args=[s.pk,action]),data or {})
    def review_data(self,**extra):
        return {"accuracy":"91.500","latency_ms":"23.100","memory_mb":"15.0","provenance":"synthetic-run-001","notes":"independent mock evidence",**extra}
    def test_auth_required(self):
        self.assertEqual(self.client.get(reverse("home")).status_code,302)
        self.assertEqual(self.client.post(reverse("submit",args=[self.c.pk])).status_code,302)
    def test_real_login(self):
        self.assertTrue(self.client.login(username="researcher",password="long-example-only-password"))
        self.assertContains(self.client.get("/"),"Synthetic research challenge")
    def test_upload_attribution_and_no_forged_score(self):
        f=artifact(); sha=hashlib.sha256(f.read()).hexdigest(); f.seek(0)
        self.assertEqual(self.upload(f=f,extra={"owner":self.other.pk,"state":"published","accuracy":100}).status_code,302)
        s=Submission.objects.get(); self.assertEqual(s.owner,self.owner); self.assertEqual(s.state,"pending"); self.assertEqual(s.sha256,sha)
        self.assertFalse(Evaluation.objects.exists()); self.assertEqual(s.events.count(),1)
    def test_cross_participant_download_and_detail(self):
        s=self.submission(); self.client.force_login(self.other)
        for route in ("detail","download"): self.assertEqual(self.client.get(reverse(route,args=[s.pk])).status_code,404)
    def test_outsider_cannot_access_challenge(self):
        self.client.force_login(self.outside)
        for route in ("leaderboard","leaderboard_api","submit"): self.assertEqual(self.client.get(reverse(route,args=[self.c.pk])).status_code,404)
    def test_member_download_is_attachment(self):
        s=self.submission(); r=self.client.get(reverse("download",args=[s.pk]))
        self.assertIn("attachment",r["Content-Disposition"]); self.assertEqual(hashlib.sha256(b"".join(r.streaming_content)).hexdigest(),s.sha256)
    def test_invalid_extension(self):
        self.assertContains(self.upload(f=SimpleUploadedFile("file.exe",b"PK\x03\x04")),"Upload a ZIP")
        self.assertFalse(Submission.objects.exists())
    def test_invalid_signature(self):
        self.assertContains(self.upload(f=SimpleUploadedFile("file.zip",b"invalid")),"does not have a ZIP")
    def test_duplicate(self):
        self.submission(); self.assertContains(self.upload(),"already been submitted"); self.assertEqual(Submission.objects.count(),1)
    def test_deadline(self):
        Challenge.objects.filter(pk=self.c.pk).update(closes_at=timezone.now()-timedelta(seconds=1))
        self.assertContains(self.upload(),"Challenge is closed"); self.assertFalse(Submission.objects.exists())
    def test_non_reviewer_denied(self):
        s=self.submission(); self.assertEqual(self.act(s,"review",self.review_data(),who=self.other).status_code,404)
    def test_self_review_denied(self):
        self.c.reviewers.add(self.owner); s=self.submission(); self.assertEqual(self.act(s,"review",self.review_data(),who=self.owner).status_code,404)
    def test_publish_requires_review(self):
        s=self.submission(); self.assertEqual(self.act(s,"publish").status_code,409)
    def test_invalid_metrics(self):
        s=self.submission(); self.assertEqual(self.act(s,"review",self.review_data(accuracy="110")).status_code,400); self.assertFalse(Evaluation.objects.exists())
    def test_review_publish_and_audit(self):
        s=self.submission(); self.assertEqual(self.act(s,"review",self.review_data()).status_code,302)
        self.assertEqual(self.act(s,"review",self.review_data()).status_code,409)
        self.client.force_login(self.owner); self.assertEqual(self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"],[])
        self.assertNotContains(self.client.get(reverse("detail",args=[s.pk])),"91.500")
        self.assertEqual(self.act(s,"publish").status_code,302); self.assertEqual(self.act(s,"publish").status_code,409)
        self.client.force_login(self.owner); self.assertEqual(self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"][0]["accuracy"],"91.500")
        self.assertEqual(list(AuditEvent.objects.values_list("action",flat=True)),["submitted","review","publish"])
        self.assertContains(self.client.get(reverse("leaderboard",args=[self.c.pk])),"Algorithm A")
    def test_rejection(self):
        s=self.submission(); self.assertEqual(self.act(s,"reject",{"reason":"Missing benchmark evidence"}).status_code,302)
        self.assertEqual(self.act(s,"review",self.review_data()).status_code,409)
        self.client.force_login(self.owner); self.assertContains(self.client.get(reverse("detail",args=[s.pk])),"Missing benchmark evidence")
    def test_csrf(self):
        c=Client(enforce_csrf_checks=True); c.force_login(self.owner)
        self.assertEqual(c.post(reverse("submit",args=[self.c.pk]),{"title":"X"}).status_code,403)
    def test_health(self):
        self.assertEqual(self.client.get("/health/live/").json(),{"status":"ok"})
        self.assertEqual(self.client.get("/health/ready/").json(),{"status":"ready"})
    def test_leaderboard_benchmark_scope(self):
        s=self.submission()
        self.act(s,"review",self.review_data()); self.act(s,"publish")
        Challenge.objects.filter(pk=self.c.pk).update(benchmark_version="v2")
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"],[])
    def test_rank_tiebreak(self):
        first=self.submission()
        self.act(first,"review",self.review_data(latency_ms="30")); self.act(first,"publish")
        self.assertEqual(self.upload(who=self.other,f=artifact("other")).status_code,302)
        second=Submission.objects.get(owner=self.other)
        self.act(second,"review",self.review_data(latency_ms="20")); self.act(second,"publish")
        self.client.force_login(self.owner)
        self.assertEqual([r["latency_ms"] for r in self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"]],["20.000","30.000"])
    def test_upload_size(self):
        self.assertContains(self.upload(f=SimpleUploadedFile("large.zip",b"PK\x03\x04"+b"a"*(10*1024*1024))),"Upload a ZIP")
        self.assertFalse(Submission.objects.exists())
    def test_membership_revocation(self):
        s=self.submission()
        self.c.members.remove(self.owner)
        self.assertEqual(self.client.get(reverse("detail",args=[s.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse("download",args=[s.pk])).status_code,404)
    def test_no_private_cache(self):
        self.client.force_login(self.owner)
        self.assertIn("no-store",self.client.get("/").headers["Cache-Control"])
    def test_withdraw_and_correct_preserves_evidence(self):
        from .models import EvaluationArchive
        s=self.submission()
        self.act(s,"review",self.review_data()); self.act(s,"publish")
        self.assertEqual(self.act(s,"withdraw",{"reason":"wrong benchmark run"}).status_code,302)
        self.assertEqual(EvaluationArchive.objects.get().reason,"wrong benchmark run")
        self.assertFalse(Evaluation.objects.exists())
        self.assertEqual(self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"],[])
        self.act(s,"review",self.review_data(accuracy="88")); self.act(s,"publish")
        self.assertEqual(self.client.get(reverse("leaderboard_api",args=[self.c.pk])).json()["results"][0]["accuracy"],"88.000")
        self.assertEqual(str(EvaluationArchive.objects.get().accuracy),"91.500")
    def test_archive_path_traversal_rejected(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z: z.writestr("../escape.txt","not extracted")
        self.assertContains(self.upload(f=SimpleUploadedFile("bad.zip",b.getvalue())),"Unsafe")
        self.assertFalse(Submission.objects.exists())
    def test_forged_archive_header_rejected(self):
        self.assertContains(self.upload(f=SimpleUploadedFile("bad.zip",b"PK\x03\x04garbage")),"Invalid ZIP")
    def test_review_form_entrypoint(self):
        s=self.submission(); self.client.force_login(self.reviewer)
        response=self.client.get(reverse("detail",args=[s.pk]))
        self.assertContains(response,'id="id_accuracy"')
        self.assertContains(response,'id="id_latency_ms"')
        self.assertContains(response,'id="id_memory_mb"')
