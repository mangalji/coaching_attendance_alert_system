"""Deployment settings. Select with DJANGO_SETTINGS_MODULE=config.settings.production in .env.

The single SSL switch (SSL=True/False in .env) mirrors how this project's sibling ERP
app is configured: SSL=True enforces HTTPS redirects and marks cookies Secure+HSTS;
set it False only for a short-lived deployment that genuinely has no TLS yet.
"""
import os

from .base import *  # noqa: F401,F403

DEBUG = False

if not SECRET_KEY or SECRET_KEY.startswith("dev-only-insecure-key") or len(SECRET_KEY) < 20:
    raise RuntimeError(
        "Set a real DJANGO_SECRET_KEY (a long random value) in .env before using "
        "production settings."
    )

EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Falls back to the plain filename instead of a 500 if collectstatic hasn't been
    # run yet (or was run under a different DEBUG) - see core/storage.py.
    "staticfiles": {"BACKEND": "core.storage.LenientManifestStaticFilesStorage"},
}
WHITENOISE_USE_FINDERS = False

SSL = os.getenv("SSL", "True").lower() == "true"
SESSION_COOKIE_SECURE = SSL
CSRF_COOKIE_SECURE = SSL
SECURE_SSL_REDIRECT = SSL
SECURE_HSTS_SECONDS = 31536000 if SSL else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = SSL

# Only set this if the app is genuinely behind a reverse proxy/load balancer that
# terminates TLS and sets X-Forwarded-Proto itself (nginx, Cloudflare, most PaaS).
# Blindly trusting this header with no such proxy in front lets a client fake "https"
# on a plain HTTP request, so it's a separate, explicit opt-in from SSL above.
if os.getenv("SECURE_PROXY_SSL_HEADER", "").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

DJANGO_ADMIN_ENABLED = os.getenv("DJANGO_ADMIN_ENABLED", "False").lower() == "true"
