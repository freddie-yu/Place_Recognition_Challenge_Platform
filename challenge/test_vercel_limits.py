from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, RequestFactory, override_settings
from django.http import HttpResponse
from challenge.forms import SubmissionForm
from challenge.cloud_gate import PilotAccessMiddleware
import base64

@override_settings(ARTIFACT_MAX_BYTES=3*1024*1024, PILOT_MAX_REQUEST_BYTES=4*1024*1024,
    PILOT_ACCESS_PASSWORD="ci-only-password-1234567890")
class VercelLimitsTests(SimpleTestCase):
    def test_form_enforces_three_mib_before_zip_analysis(self):
        f=SubmissionForm({"title":"Synthetic"}, {"artifact":SimpleUploadedFile("oversize.zip", b"PK\x03\x04"+b"x"*(3*1024*1024))})
        self.assertFalse(f.is_valid())
        self.assertIn("3 MiB", str(f.errors["artifact"]))
        self.assertEqual(f.artifact_max_mib,3)
    def test_request_cap_does_not_change_normal_docker_defaults(self):
        gate=PilotAccessMiddleware(lambda request: HttpResponse("ok"))
        auth="Basic "+base64.b64encode(b"pilot:ci-only-password-1234567890").decode()
        req=RequestFactory().post("/submit/",HTTP_AUTHORIZATION=auth)
        req.META["CONTENT_LENGTH"]=str(4*1024*1024+1)
        self.assertEqual(gate(req).status_code,413)
