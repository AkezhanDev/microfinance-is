#!/bin/sh
# Build step for Render (free plan). The free plan has no preDeployCommand,
# so everything that prepares the site runs here. Safe to run again and again.
set -e

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# The login limit keeps its counters in a database table.
python manage.py createcachetable
# Database roles for the collector and read-only access. A failure is only a warning.
python manage.py db_roles || echo "Warning: database roles were not created."

if [ -z "$DEMO_PASSWORD" ]; then
  echo "Warning: DEMO_PASSWORD is not set. New demo users get the public demo password."
fi
python manage.py seed_demo --if-empty
