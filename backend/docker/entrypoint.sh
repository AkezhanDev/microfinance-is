#!/bin/sh
# Starts the site: wait for the database, build tables, add demo data once, run the server.
set -e
python docker/wait_for_db.py
python manage.py migrate --noinput
python manage.py seed_demo --if-empty
exec python manage.py runserver 0.0.0.0:8000
