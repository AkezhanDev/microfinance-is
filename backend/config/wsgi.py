"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

Two small additions for Render (free plan):
- /healthz is answered here, before Django starts any work: no database, no session,
  no ALLOWED_HOSTS check. Render uses it as the health check, and the keep-alive thread calls it.
- the keep-alive thread starts here (only if KEEPALIVE_URL is set), not for manage.py or tests.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

django_application = get_wsgi_application()

from config import keepalive  # noqa: E402  (after Django is ready, to be safe)

keepalive.start()


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD")
    if environ.get("PATH_INFO") == "/healthz" and method in ("GET", "HEAD"):
        start_response("200 OK", [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Content-Length", "2"),
            ("Cache-Control", "no-store"),
        ])
        return [b"" if method == "HEAD" else b"ok"]
    return django_application(environ, start_response)
