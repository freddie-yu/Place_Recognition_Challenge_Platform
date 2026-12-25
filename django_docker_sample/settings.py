"""Production defaults are fail-closed; local development must be explicit."""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DJANGO_DEBUG") == "1"
TEST = os.getenv("DJANGO_TEST") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG or TEST:
        SECRET_KEY = "local-only-not-for-production-" * 3
    else:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY required")
if not (DEBUG or TEST) and len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("Generate a random secret of at least 50 characters")
ALLOWED_HOSTS = [x.strip() for x in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG or TEST else "").split(",") if x.strip()]
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Explicit DJANGO_ALLOWED_HOSTS required")
ROOT_URLCONF = "django_docker_sample.urls"
WSGI_APPLICATION = "django_docker_sample.wsgi.application"
INSTALLED_APPS = ["django.contrib.admin","django.contrib.auth","django.contrib.contenttypes",
                  "django.contrib.sessions","django.contrib.messages","django.contrib.staticfiles","challenge"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","whitenoise.middleware.WhiteNoiseMiddleware",
              "django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware",
              "django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware",
              "django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware",
              "challenge.middleware.PrivateResponseMiddleware"]
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True,
              "OPTIONS":{"context_processors":["django.template.context_processors.request",
                  "django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
if os.getenv("DB_ENGINE") == "sqlite" and (DEBUG or TEST):
    DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR / "dev.sqlite3"}}
else:
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise ImproperlyConfigured("POSTGRES_PASSWORD required; only explicit dev/test may use SQLite")
    DATABASES = {"default":{"ENGINE":"django.db.backends.postgresql","NAME":os.getenv("POSTGRES_DB","challenge"),
        "USER":os.getenv("POSTGRES_USER","challenge"),"PASSWORD":password,
        "HOST":os.getenv("POSTGRES_HOST","db"),"PORT":os.getenv("POSTGRES_PORT","5432"),
        "CONN_MAX_AGE":60,"CONN_HEALTH_CHECKS":True,
        "OPTIONS":{"connect_timeout":5,"sslmode":os.getenv("POSTGRES_SSLMODE","prefer" if DEBUG or TEST else "require")}}}
AUTH_PASSWORD_VALIDATORS = [{"NAME":f"django.contrib.auth.password_validation.{v}"} for v in
     ("UserAttributeSimilarityValidator","MinimumLengthValidator","CommonPasswordValidator","NumericPasswordValidator")]
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {"default":{"BACKEND":"django.core.files.storage.FileSystemStorage"},
            "staticfiles":{"BACKEND":"whitenoise.storage.CompressedManifestStaticFilesStorage"}}
MEDIA_ROOT = Path(os.getenv("PRIVATE_MEDIA_ROOT", BASE_DIR / "private-media"))
MEDIA_URL = "/private-not-served/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o700
DATA_UPLOAD_MAX_MEMORY_SIZE = 128 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 256 * 1024
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
if not (DEBUG or TEST):
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    # Only this host: operator may control neither parent nor subdomains. Do not preload by default.
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]
    if os.getenv("TRUST_TLS_PROXY") == "1":
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.getenv("CSRF_TRUSTED_ORIGINS","").split(",") if x.strip()]
LOGGING = {"version":1,"disable_existing_loggers":False,
           "handlers":{"console":{"class":"logging.StreamHandler"}},
           "loggers":{"challenge":{"handlers":["console"],"level":"INFO","propagate":False}}}
