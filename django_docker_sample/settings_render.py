"""Explicit, synthetic-data-only Render/Neon profile. No filesystem fallback."""
import os
import re
from urllib.parse import urlsplit
from django.core.exceptions import ImproperlyConfigured
from psycopg.conninfo import conninfo_to_dict

def required(key):
    value = os.environ.get(key, "")
    if not value:
        raise ImproperlyConfigured(f"{key} required")
    return value

if os.environ.get("DJANGO_DEBUG") == "1" or os.environ.get("DJANGO_TEST") == "1":
    raise ImproperlyConfigured("Render pilot must use production settings.")
host = required("RENDER_EXTERNAL_HOSTNAME")
if not re.fullmatch(r"[a-z0-9-]+\.onrender\.com", host):
    raise ImproperlyConfigured("Use the dedicated Render hostname for the first pilot.")
try:
    db = conninfo_to_dict(required("DATABASE_URL"))
except Exception:
    raise ImproperlyConfigured("Invalid direct Neon DATABASE_URL.") from None
if not all(db.get(k) for k in ("dbname","user","password","host")) or not db["host"].endswith(".neon.tech") or "-pooler." in db["host"]:
    raise ImproperlyConfigured("Use a dedicated, direct Neon PostgreSQL endpoint.")
os.environ.update({"DJANGO_ALLOWED_HOSTS":host, "CSRF_TRUSTED_ORIGINS":"https://"+host,
    "POSTGRES_DB":db["dbname"],"POSTGRES_USER":db["user"],
    "POSTGRES_PASSWORD":db["password"],"POSTGRES_HOST":db["host"],
    "POSTGRES_PORT":db.get("port","5432"),"POSTGRES_SSLMODE":"verify-full","TRUST_TLS_PROXY":"1"})
from .settings import *  # noqa: E402,F403
DATABASES["default"]["OPTIONS"].update({"sslmode":"verify-full","sslrootcert":"/etc/ssl/certs/ca-certificates.crt",
    "channel_binding":"require","connect_timeout":15})
DATABASES["default"]["CONN_MAX_AGE"] = 0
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
# Secure edge-only profile: invite gate in addition to individual Django sessions.
MIDDLEWARE.insert(1, "challenge.cloud_gate.PilotAccessMiddleware")
# Render checks this constant endpoint without touching a sleeping database or storage.
SECURE_REDIRECT_EXEMPT = [r"^health/live/$"]
