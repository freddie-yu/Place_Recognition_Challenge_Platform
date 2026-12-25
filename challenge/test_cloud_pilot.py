import base64
import io
from django.test import SimpleTestCase, RequestFactory, override_settings
from django.http import HttpResponse
from django.core.files.base import ContentFile
from django.core.exceptions import SuspiciousFileOperation
from botocore.response import StreamingBody
from botocore.stub import Stubber
from challenge.cloud_storage import PrivateS3Storage
from challenge.cloud_gate import PilotAccessMiddleware

KEY = "artifacts/" + "a"*32 + ".zip"
@override_settings(ARTIFACT_S3_ENDPOINT="https://example.invalid", ARTIFACT_S3_REGION="us-east-1",
    ARTIFACT_S3_BUCKET="private-artifacts", ARTIFACT_S3_ACCESS_KEY="ci-only",
    ARTIFACT_S3_SECRET_KEY="ci-only")
class StorageTests(SimpleTestCase):
    def setUp(self):
        self.storage = PrivateS3Storage()
        self.params = {"Bucket":"private-artifacts","Key":KEY}
        self.stub = Stubber(self.storage.client)
        self.stub.activate()
        self.addCleanup(self.stub.deactivate)

    def test_private_upload_download_and_delete(self):
        from botocore.stub import ANY
        data = b"synthetic"
        self.stub.add_client_error("head_object",service_error_code="404",http_status_code=404,expected_params=self.params)
        self.stub.add_response("put_object",{},dict(self.params,Body=ANY,ContentLength=len(data),ContentType="application/zip",CacheControl="private, no-store"))
        self.assertEqual(self.storage.save(KEY, ContentFile(data)), KEY)
        self.stub.add_response("get_object",{"Body":StreamingBody(io.BytesIO(data),len(data)), "ContentLength":len(data)}, self.params)
        with self.storage.open(KEY) as result:
            self.assertEqual(result.read(), data)
        self.stub.add_response("delete_object",{},self.params)
        self.storage.delete(KEY)
        self.stub.assert_no_pending_responses()

    def test_not_found_and_permission_denied_are_distinct(self):
        from botocore.exceptions import ClientError
        self.stub.add_client_error("get_object",service_error_code="NoSuchKey",http_status_code=404,expected_params=self.params)
        with self.assertRaises(FileNotFoundError): self.storage.open(KEY)
        self.stub.add_client_error("head_object",service_error_code="AccessDenied",http_status_code=403,expected_params=self.params)
        with self.assertRaises(ClientError): self.storage.exists(KEY)
        self.stub.assert_no_pending_responses()

    def test_path_and_public_url_denied(self):
        with self.assertRaises(SuspiciousFileOperation): self.storage.exists("../bad.zip")
        with self.assertRaises(NotImplementedError): self.storage.url(KEY)

@override_settings(PILOT_ACCESS_PASSWORD="ci-only-password-1234567890")
class GateTests(SimpleTestCase):
    def setUp(self):
        self.rf=RequestFactory()
        self.gate=PilotAccessMiddleware(lambda request: HttpResponse("ok"))
        self.auth="Basic "+base64.b64encode(b"pilot:ci-only-password-1234567890").decode()
    def test_gate_requires_invitation_but_liveness_is_public(self):
        self.assertEqual(self.gate(self.rf.get("/login/")).status_code,401)
        self.assertEqual(self.gate(self.rf.get("/health/live/")).status_code,200)
        self.assertEqual(self.gate(self.rf.get("/health/ready/")).status_code,401)
        result=self.gate(self.rf.get("/login/",HTTP_AUTHORIZATION=self.auth))
        self.assertEqual(result.status_code,200)
        self.assertIn("frame-ancestors",result["Content-Security-Policy"])
    def test_oversized_request_blocked(self):
        request=self.rf.post("/submit/",HTTP_AUTHORIZATION=self.auth)
        request.META["CONTENT_LENGTH"]=str(12*1024*1024)
        self.assertEqual(self.gate(request).status_code,413)
