"""Settings for Render + Neon: DATABASE_URL, the HTTPS proxy header, the database cache."""
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.settings import database_from_url

from .api_base import ApiBase
from .helpers import PASSWORD

SETTINGS_FILE = Path(settings.BASE_DIR) / "config" / "settings.py"


def load_settings(remove=(), **env):
    """Run settings.py again with another environment (like a real start) and return its values."""
    spec = importlib.util.spec_from_file_location("settings_copy", SETTINGS_FILE)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, env), mock.patch.object(sys, "argv", ["manage.py", "check"]):
        for name in remove:
            os.environ.pop(name, None)
        spec.loader.exec_module(module)
    return module


class DatabaseUrlTests(SimpleTestCase):
    def test_all_parts_are_read(self):
        db = database_from_url("postgresql://neo:pw1@db.example.com:5433/neondb?sslmode=require")
        self.assertEqual(db["USER"], "neo")
        self.assertEqual(db["PASSWORD"], "pw1")
        self.assertEqual(db["HOST"], "db.example.com")
        self.assertEqual(db["PORT"], "5433")
        self.assertEqual(db["NAME"], "neondb")
        self.assertEqual(db["OPTIONS"], {"sslmode": "require"})
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(db["TIME_ZONE"], "Asia/Almaty")

    def test_special_characters_in_the_password_and_user(self):
        db = database_from_url("postgres://us%40er:p%40ss%2Fw%3Ard%23%25@host/db")
        self.assertEqual(db["USER"], "us@er")
        self.assertEqual(db["PASSWORD"], "p@ss/w:rd#%")

    def test_a_raw_at_sign_in_the_password_still_works(self):
        db = database_from_url("postgresql://user:pa@ss@host/db")
        self.assertEqual((db["PASSWORD"], db["HOST"]), ("pa@ss", "host"))

    def test_no_port_and_no_sslmode(self):
        db = database_from_url("postgresql://u:p@host/db")
        self.assertEqual(db["PORT"], "")
        self.assertNotIn("OPTIONS", db)  # Django then uses the library default

    def test_other_query_values_are_ignored(self):
        db = database_from_url("postgresql://u:p@host/db?sslmode=verify-full&channel_binding=require&x=1")
        self.assertEqual(db["OPTIONS"], {"sslmode": "verify-full"})

    def test_only_a_postgres_url_is_accepted(self):
        with self.assertRaises(ImproperlyConfigured):
            database_from_url("mysql://u:p@host/db")


class SettingsFromEnvironmentTests(SimpleTestCase):
    def test_with_database_url_connections_are_reused_and_checked(self):
        s = load_settings(DATABASE_URL="postgresql://u:p@host/db?sslmode=require")
        db = s.DATABASES["default"]
        self.assertEqual((db["HOST"], db["NAME"]), ("host", "db"))
        self.assertEqual(db["CONN_MAX_AGE"], 60)
        self.assertIs(db["CONN_HEALTH_CHECKS"], True)

    def test_without_database_url_the_postgres_variables_work_as_before(self):
        s = load_settings(
            remove=["DATABASE_URL"], POSTGRES_DB="d", POSTGRES_USER="u", POSTGRES_PASSWORD="p",
            POSTGRES_HOST="db", POSTGRES_PORT="5432",
        )
        self.assertEqual(s.DATABASES["default"], {
            "ENGINE": "django.db.backends.postgresql", "NAME": "d", "USER": "u", "PASSWORD": "p",
            "HOST": "db", "PORT": "5432", "TIME_ZONE": "Asia/Almaty",
        })

    def test_an_empty_database_url_counts_as_missing(self):
        s = load_settings(DATABASE_URL="", POSTGRES_HOST="db")
        self.assertEqual(s.DATABASES["default"]["HOST"], "db")

    def test_https_proxy_header_only_when_asked(self):
        on = load_settings(BEHIND_HTTPS_PROXY="1")
        self.assertEqual(on.SECURE_PROXY_SSL_HEADER, ("HTTP_X_FORWARDED_PROTO", "https"))
        off = load_settings(remove=["BEHIND_HTTPS_PROXY"])
        self.assertFalse(hasattr(off, "SECURE_PROXY_SSL_HEADER"))

    def test_no_ssl_redirect_and_hsts_off_by_default(self):
        s = load_settings(remove=["SECURE_HSTS_SECONDS"], BEHIND_HTTPS_PROXY="1")
        self.assertIs(s.SECURE_SSL_REDIRECT, False)
        self.assertEqual(s.SECURE_HSTS_SECONDS, 0)
        self.assertEqual(load_settings(SECURE_HSTS_SECONDS="3600").SECURE_HSTS_SECONDS, 3600)

    def test_the_forwarded_proto_header_makes_the_request_secure(self):
        request = RequestFactory().get("/", HTTP_X_FORWARDED_PROTO="https")
        self.assertFalse(request.is_secure())
        with override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https")):
            self.assertTrue(request.is_secure())

    def test_production_without_a_key_does_not_start(self):
        with self.assertRaises(ImproperlyConfigured):
            load_settings(DEBUG="0", remove=["SECRET_KEY", "SECRET_KEY_FILE"])

    def test_the_key_comes_from_the_environment_then_the_key_file(self):
        key_file = Path(self.enterContext(tempfile.TemporaryDirectory())) / "key"
        key_file.write_text("key-from-the-file-" + "f" * 40 + "\n")
        self.assertEqual(load_settings(DEBUG="0", SECRET_KEY="", SECRET_KEY_FILE=str(key_file)).SECRET_KEY,
                         "key-from-the-file-" + "f" * 40)
        self.assertEqual(load_settings(DEBUG="0", SECRET_KEY="k" * 50, SECRET_KEY_FILE=str(key_file)).SECRET_KEY, "k" * 50)

    def test_development_without_a_key_gets_a_new_random_one(self):
        first = load_settings(DEBUG="1", remove=["SECRET_KEY", "SECRET_KEY_FILE"]).SECRET_KEY
        second = load_settings(DEBUG="1", remove=["SECRET_KEY", "SECRET_KEY_FILE"]).SECRET_KEY
        self.assertGreaterEqual(len(first), 50)
        self.assertNotEqual(first, second)

    def test_production_cache_is_the_database_cache(self):
        s = load_settings()
        self.assertEqual(s.CACHES["default"]["BACKEND"], "django.core.cache.backends.db.DatabaseCache")
        self.assertEqual(s.CACHES["default"]["LOCATION"], "django_cache")
        self.assertEqual((s.LOGIN_IP_LIMIT, s.TRUSTED_PROXY_HOPS), (20, 1))
        tuned = load_settings(LOGIN_IP_LIMIT="7", TRUSTED_PROXY_HOPS="2")
        self.assertEqual((tuned.LOGIN_IP_LIMIT, tuned.TRUSTED_PROXY_HOPS), (7, 2))

    def test_tests_keep_the_memory_cache(self):
        self.assertIn("locmem", settings.CACHES["default"]["BACKEND"])


class LoginLimitWithDatabaseCacheTests(ApiBase):
    """The same limit, but with the production cache (a table made by createcachetable)."""

    def test_the_counters_work_in_the_database_cache(self):
        production = load_settings().CACHES
        with override_settings(CACHES=production):
            call_command("createcachetable", verbosity=0)
            cache.clear()
            c = self.as_user()
            for _ in range(4):
                self.assertEqual(c.post("/api/auth/login/", {"username": "officer1", "password": "bad"}, format="json").status_code, 400)
            self.assertEqual(c.post("/api/auth/login/", {"username": "officer1", "password": "bad"}, format="json").status_code, 429)
            # blocked: even the right password is refused
            self.assertEqual(c.post("/api/auth/login/", {"username": "officer1", "password": PASSWORD}, format="json").status_code, 429)
            # the IP counter is in the table too
            self.assertEqual(c.post("/api/auth/login/", {"username": "officer2", "password": PASSWORD}, format="json").status_code, 200)
