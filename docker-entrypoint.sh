#!/bin/sh
# Render's free tier has no shell/SSH access and no "pre-deploy command" (paid-plan
# only features), so first-time setup (creating the institute + first admin) can't be
# run as a separate one-off command there. Instead: migrations always run on boot, and
# setup_institute runs on boot too, but only once - the moment an Institute row exists
# (created either this way or later edited by hand on the Settings page), later boots
# skip it, so a restart can never silently overwrite an admin's own Settings changes.
set -e

python manage.py migrate --noinput

if [ -n "$INITIAL_ADMIN_EMAIL" ] && [ -n "$INITIAL_ADMIN_PASSWORD" ]; then
    if python manage.py shell -c "import sys; from core.models import Institute; sys.exit(0 if Institute.objects.exists() else 1)"; then
        echo "Institute already set up - skipping setup_institute."
    else
        python manage.py setup_institute \
            --name "${INITIAL_INSTITUTE_NAME:-My Institute}" \
            --admin-email "$INITIAL_ADMIN_EMAIL" \
            --admin-password "$INITIAL_ADMIN_PASSWORD"
    fi
fi

exec gunicorn config.wsgi:application -b "0.0.0.0:${PORT:-8000}" --workers 3
