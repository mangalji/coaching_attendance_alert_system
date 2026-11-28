"""Loads .env into os.environ before Django (and DJANGO_SETTINGS_MODULE) is decided.

Kept dependency-free and import-safe before Django is set up at all, since the whole
point is letting .env itself choose which settings module (local/production) loads -
if this only ran inside a settings module, it would run too late to affect that choice.
"""
import os
from pathlib import Path


def load():
    path = Path(__file__).resolve().parent.parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
