import os

from .envfile import load

load()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
