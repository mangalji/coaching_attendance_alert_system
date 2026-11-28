"""Localhost / development settings. Selected by DJANGO_SETTINGS_MODULE=config.settings.local
in .env (this is also manage.py/wsgi.py's fallback when .env doesn't set it at all)."""
import os
import sys

from .base import *  # noqa: F401,F403

DEBUG = True

# No real SMTP/SSL setup needed locally: OTP codes, invites, and reset links print to
# the console instead of being emailed, unless EMAIL_BACKEND is set in .env to test
# real delivery against a local server.
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")

# Plain (unhashed) static files so `runserver` works without ever running collectstatic.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
WHITENOISE_USE_FINDERS = True

# No HTTPS locally: plain-HTTP cookies and no SSL redirect, so http://localhost works.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0

# The admin site and Django's own /admin/ are convenient to have on by default locally.
DJANGO_ADMIN_ENABLED = os.getenv("DJANGO_ADMIN_ENABLED", "True").lower() == "true"

if "test" not in sys.argv:
    print("Django is running with LOCAL (DEBUG=True) settings. "
          "Set DJANGO_SETTINGS_MODULE=config.settings.production in .env for a real deployment.")
