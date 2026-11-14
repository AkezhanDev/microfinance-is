"""Keep a free Render service awake.

Render stops a free web service after 15 minutes without traffic. The first visit after that
takes about a minute, which is bad for a live demo. So the service asks its own public health
address from time to time. The address (/healthz) does not touch the database, so Neon can sleep.

Switched on only when the environment variable KEEPALIVE_URL is set, for example
    KEEPALIVE_URL=https://mf55-api.onrender.com/healthz
KEEPALIVE_INTERVAL is the number of seconds between two pings (default 600).
Started from wsgi.py only, so manage.py commands and tests never start it.
"""
import logging
import os
import threading
import urllib.request
from urllib.parse import urlparse

log = logging.getLogger("loans.keepalive")

DEFAULT_INTERVAL = 600  # 10 minutes
TIMEOUT = 10  # seconds
_stop = threading.Event()  # only the tests use it, to end the thread


def ping(url):
    """One GET request. Every error is swallowed: a failed ping must never hurt the website."""
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            log.info("keep-alive ping %s -> %s", url, response.status)
    except Exception as error:  # noqa: BLE001  (any error: network, timeout, HTTP 5xx ...)
        log.info("keep-alive ping %s failed: %s", url, error)


def _loop(url, interval):
    while not _stop.wait(interval):  # waits `interval` seconds, or ends when stop() is called
        ping(url)


def stop():
    _stop.set()


def start():
    """Start the ping thread (one per process). Returns the thread, or None when it is switched off."""
    url = os.environ.get("KEEPALIVE_URL", "").strip()
    if not url:
        return None
    if urlparse(url).scheme not in ("http", "https"):
        log.warning("KEEPALIVE_URL must start with http:// or https:// : keep-alive is off")
        return None
    try:
        interval = float(os.environ.get("KEEPALIVE_INTERVAL", DEFAULT_INTERVAL))
    except ValueError:
        interval = DEFAULT_INTERVAL
    if interval <= 0:
        interval = DEFAULT_INTERVAL
    _stop.clear()
    thread = threading.Thread(target=_loop, args=(url, interval), name="keepalive", daemon=True)
    thread.start()
    return thread
