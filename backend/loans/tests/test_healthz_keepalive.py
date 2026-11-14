"""The /healthz answer (WSGI level) and the keep-alive thread."""
import io
import os
import threading
import wsgiref.util
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import Resolver404, resolve

from config import keepalive
from config.wsgi import application


def call(method, path, host="localhost"):
    """Call the real WSGI application like gunicorn does. Returns (status, headers, body)."""
    environ = {}
    wsgiref.util.setup_testing_defaults(environ)
    environ.update(REQUEST_METHOD=method, PATH_INFO=path, HTTP_HOST=host, **{"wsgi.input": io.BytesIO()})
    seen = {}

    def start_response(status, headers, exc_info=None):
        seen["status"], seen["headers"] = status, dict(headers)

    body = b"".join(application(environ, start_response))
    return seen["status"], seen["headers"], body


class HealthzTests(TestCase):
    def test_get_and_head_answer_ok(self):
        status, headers, body = call("GET", "/healthz")
        self.assertEqual((status, body), ("200 OK", b"ok"))
        self.assertEqual(headers["Content-Length"], "2")
        status, _, body = call("HEAD", "/healthz")
        self.assertEqual((status, body), ("200 OK", b""))  # no body for HEAD

    def test_it_does_not_touch_the_database(self):
        with CaptureQueriesContext(connection) as queries:
            call("GET", "/healthz")
            call("HEAD", "/healthz")
        self.assertEqual(len(queries), 0)

    def test_no_host_check(self):
        # Django would answer 400 for this host, the health check does not care
        self.assertEqual(call("GET", "/healthz", host="not-allowed.example")[0], "200 OK")
        self.assertEqual(call("GET", "/api/auth/csrf/", host="not-allowed.example")[0].split()[0], "400")

    def test_other_paths_and_methods_still_reach_django(self):
        status, _, body = call("GET", "/api/auth/csrf/")
        self.assertEqual(status, "200 OK")
        self.assertIn(b"csrfToken", body)
        self.assertTrue(call("GET", "/healthz/")[0].startswith("404"))  # only the exact path
        self.assertTrue(call("POST", "/healthz")[0].startswith("404"))  # Django answers, not us
        self.assertTrue(call("GET", "/no-such-page")[0].startswith("404"))

    def test_it_is_not_a_django_route(self):
        # So it is not in the role matrix (test_api_access): that test walks the Django routes.
        with self.assertRaises(Resolver404):
            resolve("/healthz")


class StubHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.hits.append(self.path)
        self.send_response(self.server.answer)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):  # keep the test output quiet
        pass


class KeepAliveTests(SimpleTestCase):
    def start_stub(self, answer=200):
        server = HTTPServer(("127.0.0.1", 0), StubHandler)
        server.hits, server.answer = [], answer
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def test_no_env_no_thread(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("KEEPALIVE_URL", None)
            self.assertIsNone(keepalive.start())
        self.assertNotIn("keepalive", [t.name for t in threading.enumerate()])

    def test_an_empty_url_starts_nothing(self):
        for url in ("", "   "):
            with mock.patch.dict(os.environ, {"KEEPALIVE_URL": url}):
                self.assertIsNone(keepalive.start())

    def test_an_odd_url_starts_nothing(self):
        for url in ("file:///etc/passwd", "ftp://example.com/x"):
            with mock.patch.dict(os.environ, {"KEEPALIVE_URL": url}):
                with self.assertLogs("loans.keepalive", level="WARNING"):
                    self.assertIsNone(keepalive.start(), url)

    def test_with_env_it_pings_the_url_again_and_again(self):
        server = self.start_stub()
        url = f"http://127.0.0.1:{server.server_port}/healthz"
        with mock.patch.dict(os.environ, {"KEEPALIVE_URL": url, "KEEPALIVE_INTERVAL": "0.05"}):
            thread = keepalive.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(keepalive.stop)
        self.assertTrue(thread.daemon)
        for _ in range(100):
            if len(server.hits) >= 3:
                break
            threading.Event().wait(0.05)
        self.assertGreaterEqual(len(server.hits), 3)
        self.assertEqual(set(server.hits), {"/healthz"})

    def test_the_interval_defaults_to_10_minutes(self):
        for value in (None, "abc", "0", "-5"):
            env = {"KEEPALIVE_URL": "http://127.0.0.1:9/healthz"}
            if value is not None:
                env["KEEPALIVE_INTERVAL"] = value
            with mock.patch.dict(os.environ, env), mock.patch("config.keepalive.threading.Thread") as thread:
                keepalive.start()
            self.assertEqual(thread.call_args.kwargs["args"][1], 600, value)

    def test_a_ping_logs_one_short_line(self):
        server = self.start_stub()
        with self.assertLogs("loans.keepalive", level="INFO") as logs:
            keepalive.ping(f"http://127.0.0.1:{server.server_port}/healthz")
        self.assertEqual(len(logs.records), 1)
        self.assertIn("200", logs.output[0])

    def test_errors_are_swallowed(self):
        server = self.start_stub(answer=500)
        with self.assertLogs("loans.keepalive", level="INFO") as logs:
            keepalive.ping(f"http://127.0.0.1:{server.server_port}/healthz")  # HTTP 500
            keepalive.ping("http://127.0.0.1:1/healthz")  # nobody listens: connection refused
        self.assertEqual(len(logs.records), 2)
        with mock.patch("config.keepalive.urllib.request.urlopen", side_effect=ValueError("boom")):
            keepalive.ping("http://127.0.0.1:1/healthz")  # any error type
