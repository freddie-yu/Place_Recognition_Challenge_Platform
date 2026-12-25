"""Private, bounded S3 storage for the stateless cloud pilot; no public URLs."""
import re
import tempfile
from django.core.files import File
from django.core.files.storage import Storage
from django.core.exceptions import SuspiciousFileOperation
from django.conf import settings
from django.utils.functional import cached_property

MAX_BYTES = 10 * 1024 * 1024

class PrivateS3Storage(Storage):
    @cached_property
    def client(self):
        import boto3
        from botocore.config import Config
        return boto3.client(
            "s3", endpoint_url=settings.ARTIFACT_S3_ENDPOINT,
            region_name=settings.ARTIFACT_S3_REGION,
            aws_access_key_id=settings.ARTIFACT_S3_ACCESS_KEY,
            aws_secret_access_key=settings.ARTIFACT_S3_SECRET_KEY,
            config=Config(signature_version="s3v4", s3={"addressing_style":"path"},
                connect_timeout=5, read_timeout=20, retries={"max_attempts":2,"mode":"standard"},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required"),
        )

    @property
    def bucket(self):
        return settings.ARTIFACT_S3_BUCKET

    def _key(self, name):
        # FileField chooses an unguessable UUID; a user filename is never used.
        if not re.fullmatch(r"artifacts/[0-9a-f]{32}\.zip", name):
            raise SuspiciousFileOperation("Invalid artifact key.")
        return name

    def _missing(self, exc):
        return exc.response.get("Error", {}).get("Code") in ("404","NotFound","NoSuchKey")

    def exists(self, name):
        from botocore.exceptions import ClientError
        try:
            self.client.head_object(Bucket=self.bucket, Key=self._key(name))
            return True
        except ClientError as exc:
            if self._missing(exc):
                return False
            raise

    def get_available_name(self, name, max_length=None):
        name = self._key(name)
        if (max_length is not None and len(name) > max_length) or self.exists(name):
            raise SuspiciousFileOperation("Artifact key is not available.")
        return name

    def _save(self, name, content):
        name = self._key(name)
        if content.size > MAX_BYTES:
            raise SuspiciousFileOperation("Artifact exceeds maximum size.")
        content.seek(0)
        self.client.put_object(Bucket=self.bucket, Key=name, Body=content,
            ContentLength=content.size, ContentType="application/zip",
            CacheControl="private, no-store")
        return name

    def _open(self, name, mode="rb"):
        from botocore.exceptions import ClientError
        if mode != "rb":
            raise ValueError("Artifacts can only be opened in binary read mode.")
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=self._key(name))
        except ClientError as exc:
            if self._missing(exc):
                raise FileNotFoundError(name) from exc
            raise
        stream = obj["Body"]
        tmp = tempfile.SpooledTemporaryFile(max_size=256*1024, mode="w+b")
        try:
            size = 0
            for chunk in stream.iter_chunks(chunk_size=64*1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise SuspiciousFileOperation("Stored artifact exceeds maximum size.")
                tmp.write(chunk)
            if size != obj["ContentLength"]:
                raise OSError("Stored artifact transfer was incomplete.")
            tmp.seek(0)
            return File(tmp, name=name)
        except BaseException:
            tmp.close()
            raise
        finally:
            stream.close()

    def size(self, name):
        return self.client.head_object(Bucket=self.bucket, Key=self._key(name))["ContentLength"]

    def delete(self, name):
        self.client.delete_object(Bucket=self.bucket, Key=self._key(name))

    def url(self, name):
        raise NotImplementedError("Use the authorized Django download route, never a bucket URL.")
