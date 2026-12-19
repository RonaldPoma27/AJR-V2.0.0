#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py create_initial_admin
python manage.py collectstatic --noinput
exec gunicorn whale_config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 60 --access-logfile - --error-logfile -
