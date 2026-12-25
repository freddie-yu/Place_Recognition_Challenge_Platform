"""One-time first admin; no known default password and never reset existing users."""
import os
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured
User = get_user_model()
username = os.getenv("PILOT_ADMIN_USERNAME", "pilot-admin")
existing = User.objects.filter(username=username).first()
if existing is None:
    password = os.getenv("PILOT_ADMIN_PASSWORD", "")
    if len(password) < 16:
        raise ImproperlyConfigured("PILOT_ADMIN_PASSWORD required for initial deployment.")
    validate_password(password, User(username=username))
    User.objects.create_superuser(username=username, password=password)
elif not existing.is_superuser or not existing.is_active:
    raise ImproperlyConfigured("Configured pilot admin is not an active administrator.")
# Remove bootstrap password from the platform environment after first sign-in.
