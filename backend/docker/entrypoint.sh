#!/bin/sh
# Starts the API: wait for the database, build tables, add demo data once, run gunicorn.
set -e
python docker/wait_for_db.py
python manage.py migrate --noinput
python manage.py seed_demo --if-empty
# collectstatic already ran when the image was built; this is only a safety net.
[ -d staticfiles/admin ] || python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --access-logfile -
