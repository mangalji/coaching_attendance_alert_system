#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    from config.envfile import load

    load()  # populate os.environ from .env BEFORE DJANGO_SETTINGS_MODULE is resolved,
            # so .env's own choice of settings module (local/production) takes effect
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
