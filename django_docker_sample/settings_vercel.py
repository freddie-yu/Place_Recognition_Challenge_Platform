"""Vercel Hobby profile: personal synthetic-only demo, no filesystem fallback."""
import os
import re
import certifi
from urllib.parse import urlsplit
from django.core.exceptions import ImproperlyConfigured
from psycopg.conninfo import conninfo_to_dict

def required(key):
    value = os.environ.get(key, "")
    if not value:
        raise ImproperlyConfigured(f"{key} required")
    return value

if os.environ.get("DJANGO_DEBUG") == "1" or os.environ.get("DJANGO_TEST") == "1":
    raise ImproperlyConfigured("Vercel pilot requires production settings.")
hosts = []
for h in (required("PILOT_ALLOWED_HOST"), os.environ.get("VERCEL_URL"), os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")):
    if h and re.fullmatch(r"[a-z0-9-]+\.vercel\.app", h) and h not in hosts:
        hosts.append(h)
if not hosts or hosts[0] != required("PILOT_ALLOWED_HOST"):
    raise ImproperlyConfigured("Use an explicit dedicated vercel.app hostname.")
migrating = os.environ.get("PILOT_MIGRATING") == "1"
try:
    db = conninfo_to_dict(required("DATABASE_URL_UNPOOLED" if migrating else "DATABASE_URL"))
except Exception:
    raise ImproperlyConfigured("Invalid Neon PostgreSQL configuration.") from None
if not all(db.get(k) for k in ("dbname","user","password","host")) or not db["host"].endswith(".neon.tech"):
    raise ImproperlyConfigured("Use the dedicated Neon PostgreSQL endpoint.")
if migrating and "-pooler." in db["host"]:
    raise ImproperlyConfigured("Migrations must use the direct Neon endpoint.")
if not migrating and "-pooler." not in db["host"]:
    raise ImproperlyConfigured("The Vercel runtime requires the pooled Neon endpoint.")
os.environ.update({"DJANGO_ALLOWED_HOSTS":",".join(hosts),
    "CSRF_TRUSTED_ORIGINS":",".join("https://"+h for h in hosts),
    "POSTGRES_DB":db["dbname"],"POSTGRES_USER":db["user"],
    "POSTGRES_PASSWORD":db["password"],"POSTGRES_HOST":db["host"],
    "POSTGRES_PORT":db.get("port","5432"),"POSTGRES_SSLMODE":"verify-full","TRUST_TLS_PROXY":"1"})
from .settings import *  # noqa: E402,F403
DATABASES["default"]["OPTIONS"].update({"sslmode":"verify-full","sslrootcert":certifi.where(),
    "channel_binding":"require","connect_timeout":15,"prepare_threshold":None})
DATABASES["default"]["CONN_MAX_AGE"] = 0
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = not migrating
ARTIFACT_S3_ENDPOINT = required("ARTIFACT_S3_ENDPOINT")
if urlsplit(ARTIFACT_S3_ENDPOINT).scheme != "https":
    raise ImproperlyConfigured("Object storage requires HTTPS.")
ARTIFACT_S3_REGION = required("ARTIFACT_S3_REGION")
ARTIFACT_S3_BUCKET = required("ARTIFACT_S3_BUCKET")
ARTIFACT_S3_ACCESS_KEY = required("ARTIFACT_S3_ACCESS_KEY")
ARTIFACT_S3_SECRET_KEY = required("ARTIFACT_S3_SECRET_KEY")
STORAGES["default"] = {"BACKEND":"challenge.cloud_storage.PrivateS3Storage"}
PILOT_ACCESS_PASSWORD = required("PILOT_ACCESS_PASSWORD")
if len(PILOT_ACCESS_PASSWORD) < 24 or not PILOT_ACCESS_PASSWORD.isascii():
    raise ImproperlyConfigured("Generate a separate random ASCII pilot access password (24+ chars).")
MIDDLEWARE.insert(1, "challenge.cloud_gate.PilotAccessMiddleware")
ARTIFACT_MAX_BYTES = 3 * 1024 * 1024
PILOT_MAX_REQUEST_BYTES = 4 * 1024 * 1024
FILE_UPLOAD_TEMP_DIR = "/tmp"
SECURE_REDIRECT_EXEMPT = [r"^health/live/$"]
