"""Extra high-entropy invitation gate for the internet-facing synthetic pilot."""
import base64
import binascii
import secrets
from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers

CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"

class PilotAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path != "/health/live/":
            auth = request.headers.get("Authorization", "")
            supplied = b""
            if auth.startswith("Basic ") and len(auth) < 2048:
                try:
                    supplied = base64.b64decode(auth[6:], validate=True)
                except (ValueError, binascii.Error):
                    pass
            expected = ("pilot:" + settings.PILOT_ACCESS_PASSWORD).encode("ascii")
            if not secrets.compare_digest(supplied, expected):
                response = HttpResponse("Private pilot. Invitation required.", status=401)
                response["WWW-Authenticate"] = 'Basic realm="Research pilot", charset="UTF-8"'
                add_never_cache_headers(response)
                return response
            if request.method in ("POST","PUT","PATCH"):
                try:
                    size = int(request.META.get("CONTENT_LENGTH") or "0")
                except ValueError:
                    return HttpResponse(status=400)
                if size < 0 or size > getattr(settings, 'PILOT_MAX_REQUEST_BYTES', 11*1024*1024):
                    return HttpResponse("Request too large.", status=413)
        response = self.get_response(request)
        response["Content-Security-Policy"] = CSP
        return response
