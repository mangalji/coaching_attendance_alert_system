# Intentionally empty: importing config.settings.local or config.settings.production
# (set via DJANGO_SETTINGS_MODULE in .env) is what actually selects an environment.
# This file must NOT import either of them itself - as the package's __init__, it
# runs on every import of any submodule (including the one DJANGO_SETTINGS_MODULE
# names), so doing the selection here would run both environments' setup code.
