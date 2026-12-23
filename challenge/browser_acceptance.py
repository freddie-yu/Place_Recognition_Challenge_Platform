"""Independent UI test. Uses synthetic users and artifact; never seed production."""
from datetime import timedelta
import io, zipfile, tempfile, hashlib
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.utils import timezone
from playwright.sync_api import sync_playwright
from .models import Challenge, Submission, AuditEvent
class BrowserAcceptance(StaticLiveServerTestCase):
    def test_real_browser_workflow(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            U=get_user_model()
            owner=U.objects.create_user("synthetic-owner",password="synthetic-only-strong-password")
            reviewer=U.objects.create_user("synthetic-reviewer",password="synthetic-only-strong-password")
            outsider=U.objects.create_user("synthetic-outsider",password="synthetic-only-strong-password")
            c=Challenge.objects.create(name="Synthetic challenge",benchmark_version="benchmark-v1",closes_at=timezone.now()+timedelta(days=1))
            c.members.add(owner); c.reviewers.add(reviewer)
            b=io.BytesIO()
            with zipfile.ZipFile(b,"w") as z: z.writestr("readme.txt","No real algorithm or user data")
            data=b.getvalue()
            with sync_playwright() as p:
                browser=p.chromium.launch()
                contexts=[browser.new_context(viewport={"width":390,"height":844}),browser.new_context(),browser.new_context()]
                pages=[ctx.new_page() for ctx in contexts]
                for page,user in zip(pages,(owner,reviewer,outsider)):
                    page.goto(self.live_server_url+"/login/")
                    page.get_by_label("Username").fill(user.username)
                    page.get_by_label("Password").fill("synthetic-only-strong-password")
                    page.get_by_role("button",name="Sign in").click()
                    page.wait_for_url(self.live_server_url+"/")
                a,r,o=pages
                a.get_by_role("link",name="Submit artifact").click()
                a.get_by_label("Title").fill("Synthetic Algorithm")
                a.get_by_label("Description").fill("Synthetic research fixture")
                a.get_by_label("Artifact").set_input_files({"name":"fixture.zip","mimeType":"application/zip","buffer":data})
                a.get_by_role("button",name="Submit for review").click()
                a.get_by_text("Awaiting review").wait_for()
                url=a.url
                with a.expect_download() as d: a.get_by_role("link",name="Download ZIP").click()
                self.assertEqual(hashlib.sha256(d.value.path().read_bytes()).hexdigest(),hashlib.sha256(data).hexdigest())
                self.assertEqual(o.goto(url).status,404)
                r.goto(url)
                for name,value in [("Accuracy","93"),("Latency ms","27"),("Memory mb","8"),("Provenance","synthetic-v1"),("Notes","Synthetic benchmark evidence")]:
                    r.get_by_label(name,exact=True).fill(value)
                r.get_by_role("button",name="Record review").click()
                r.get_by_role("button",name="Publish verified result").click()
                a.goto(self.live_server_url+f"/challenges/{c.pk}/leaderboard/")
                a.get_by_text("93.000").wait_for()
                a.reload(); a.get_by_text("Synthetic Algorithm").wait_for()
                self.assertEqual(Submission.objects.get().state,"published")
                self.assertEqual(list(AuditEvent.objects.values_list("action",flat=True)),["submitted","review","publish"])
                browser.close()
