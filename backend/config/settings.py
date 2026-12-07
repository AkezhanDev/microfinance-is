"""Settings for the Microfinance IS (Team 10, INFT3107).

Everything that changes between computers is read from environment variables
or from a .env file in the project root (see .env.example).
"""
import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

# No key is written in the repository. Where the key comes from:
# 1. the SECRET_KEY environment value (Render makes it, see render.yaml);
# 2. else the file named in SECRET_KEY_FILE (the local Docker image makes a random one when it is built);
# 3. else, only when DEBUG=1 (local development, tests): a new random key on every start.
SECRET_KEY = os.environ.get("SECRET_KEY", "")
DEBUG = os.environ.get("DEBUG", "1") == "1"
_key_file = os.environ.get("SECRET_KEY_FILE", "")
if not SECRET_KEY and _key_file and Path(_key_file).is_file():
    SECRET_KEY = Path(_key_file).read_text().strip()
if not SECRET_KEY:
    if not DEBUG:
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured("Set SECRET_KEY (or SECRET_KEY_FILE) when DEBUG=0.")
    from django.core.management.utils import get_random_secret_key

    SECRET_KEY = get_random_secret_key()
# The site is opened on http://localhost:WEB_PORT (nginx in front of Django).
# On Render: ALLOWED_HOSTS must list the API host AND the static-site host
# (for example mf55-api.onrender.com,mf55-web.onrender.com), and CSRF_TRUSTED_ORIGINS must
# contain https://<static-site-host>, because the browser only ever talks to the static site.
WEB_PORT = os.environ.get("WEB_PORT", "8000")
ALLOWED_HOSTS = [h for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,backend").split(",") if h]
CSRF_TRUSTED_ORIGINS = [
    o
    for o in os.environ.get(
        "CSRF_TRUSTED_ORIGINS", f"http://localhost:{WEB_PORT},http://127.0.0.1:{WEB_PORT}"
    ).split(",")
    if o
]
# nginx passes the Host the browser used. Django must trust it for CSRF and links.
USE_X_FORWARDED_HOST = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "drf_spectacular_sidecar",  # Swagger files served by us, no internet needed
    "loans",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

def database_from_url(url):
    """Turns postgresql://USER:PASSWORD@HOST:PORT/NAME?sslmode=require into a Django DATABASES entry.

    Only the standard library is used. The user and the password are percent-decoded,
    so a password like "p%40ss" works. Only the sslmode option is taken from the query.
    """
    parts = urlparse(url)
    if parts.scheme not in ("postgres", "postgresql"):
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured("DATABASE_URL must start with postgresql://")
    config = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parts.path.lstrip("/")),
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname or "",
        "PORT": str(parts.port or ""),
        # The database uses the same date as the users (matters for "late" checks).
        "TIME_ZONE": "Asia/Almaty",
        # Neon closes idle connections after 5 minutes: reuse for 60 s and test before use.
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
    sslmode = parse_qs(parts.query).get("sslmode")
    if sslmode:
        config["OPTIONS"] = {"sslmode": sslmode[0]}
    return config


if os.environ.get("DATABASE_URL"):
    # Render + Neon: one connection string (use the DIRECT one, not the "-pooler" one).
    DATABASES = {"default": database_from_url(os.environ["DATABASE_URL"])}
else:
    # Docker compose and local work: separate variables.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "microfinance"),
            "USER": os.environ.get("POSTGRES_USER", "microfinance"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "microfinance"),
            "HOST": os.environ.get("POSTGRES_HOST", "127.0.0.1"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            # The database uses the same date as the users (matters for "late" checks).
            "TIME_ZONE": "Asia/Almaty",
        }
    }

# Password policy: 10+ characters, not common, not only digits, not like the username,
# at least one letter and one digit. Used by change-password and by the admin user form.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "loans.password_rules.LetterAndDigitValidator"},
]

LANGUAGE_CODE = "en"
LANGUAGES = [
    ("en", "English"),
    ("ru", "Русский"),
    ("kk", "Қазақша"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Asia/Almaty"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# The language comes only from the Accept-Language header that React sends.
# An old "django_language" cookie (from the first version) must not win, so we read another name.
LANGUAGE_COOKIE_NAME = "mf_language_not_used"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["loans.api.permissions.CsrfSessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["loans.api.permissions.HasRole"],  # a view without `roles` is closed
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "EXCEPTION_HANDLER": "loans.api.errors.api_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Microfinance IS API",
    "DESCRIPTION": "One loan from application to last payment. Session cookie + CSRF header X-CSRFToken. "
    "Language: Accept-Language en, ru or kk. Errors: {detail, code, fields}.",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    "SERVE_AUTHENTICATION": [],
}
CSRF_FAILURE_VIEW = "loans.api.errors.csrf_failure"

# Security settings that matter outside of DEBUG.
# Cookies are "Secure" only when you serve the site over HTTPS (set SECURE_COOKIES=1 then).
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "0") == "1"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 60 * 60 * 8  # 8 hours
SESSION_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SECURE = SECURE_COOKIES
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Behind the Render proxy the request reaches Django as plain HTTP. This header says it was HTTPS.
# Set BEHIND_HTTPS_PROXY=1 only when a proxy you trust sets X-Forwarded-Proto (Render does).
if os.environ.get("BEHIND_HTTPS_PROXY", "0") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# No redirect here: Render already sends HTTP to HTTPS, and a second redirect can loop.
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))

# `manage.py check --deploy` warnings that we accept on purpose:
SILENCED_SYSTEM_CHECKS = [
    "security.W008",  # SECURE_SSL_REDIRECT is off on purpose (see above)
    "drf_spectacular.W001",  # two Swagger operation names get a number suffix; harmless
]
if SECURE_HSTS_SECONDS == 0:
    SILENCED_SYSTEM_CHECKS.append("security.W004")  # HSTS is off until the owner sets SECURE_HSTS_SECONDS
if len(SECRET_KEY) >= 40:
    # Render makes a 44-character key from 256 random bits. Django wants 50 characters.
    SILENCED_SYSTEM_CHECKS.append("security.W009")

# Demo bank: the client can pay in a screen that plays the bank (no real money). 0 = off (the API answers 404).
MOCK_BANK_ENABLED = os.environ.get("MOCK_BANK_ENABLED", "1") == "1"

# Bank import limits
MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ROWS = 500  # every row costs several database queries: more rows would not fit in the 30 seconds of the web server

BACKUP_DIR = BASE_DIR / "backups"

# Login limit (see loans/api/auth_views.py): wrong passwords are counted per username and per IP.
LOGIN_IP_LIMIT = int(os.environ.get("LOGIN_IP_LIMIT", "20"))  # wrong tries per IP in 5 minutes, 0 = off
# How many proxies in front of Django we trust (Render: 1). Used to find the client IP.
# If the "loans.security" log shows the proxy address instead of the client, raise this number.
TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "1"))

# The counters live in the database, because the workers must see the same numbers
# and the Render file system is wiped on every deploy. Create the table with `manage.py createcachetable`.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
        # Enough room, so a flood of made-up usernames cannot push the real counters out.
        "OPTIONS": {"MAX_ENTRIES": 10000},
    }
}

# Our own log lines (login blocks, keep-alive pings) go to the console. Render shows it as "Logs".
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain", "stream": "ext://sys.stdout"}},
    "loggers": {
        "loans": {"handlers": ["console"], "level": "INFO"},
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},  # a 500 leaves a traceback in the log
    },
}


# Tests create many users. A fast hasher keeps the test run short (never used in real life).
import sys  # noqa: E402

if "test" in sys.argv[1:2]:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    LOGGING["handlers"]["console"] = {"class": "logging.NullHandler"}  # quiet test output (assertLogs still works)
