"""Configuración Django de AJR Data 4.0 Whale.

No introduce nombres de variables ENV nuevos. Reutiliza exclusivamente la configuración ya existente del proyecto.
"""
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Read the owner's existing local files without changing or creating them.
load_dotenv(BASE_DIR.parent / ".env", override=False)
load_dotenv(BASE_DIR / ".env", override=False)
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
if ENVIRONMENT not in {"development", "dev", "local", "testing", "test", "staging", "production", "prod"}:
    raise RuntimeError("ENVIRONMENT debe identificar un entorno reconocido")
DEBUG = ENVIRONMENT in {"development", "dev", "local", "testing", "test"}
SECRET_KEY = os.getenv("SECRET_KEY", "whale-local-development-key-not-for-production")
if not DEBUG and (not os.getenv("SECRET_KEY") or len(SECRET_KEY) < 32):
    raise RuntimeError("SECRET_KEY debe estar configurada con al menos 32 caracteres en producción")

# Hostnames locales/de test. Agregar el hostname Render exacto confirmado antes de staging;
# no se permite un wildcard compartido de onrender.com.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "whale.apps.WhaleConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "whale.middleware.PersistentIpGuardMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "whale_config.urls"
TEMPLATES = []
WSGI_APPLICATION = "whale_config.wsgi.application"
ASGI_APPLICATION = "whale_config.asgi.application"


def _database_config():
    raw = os.getenv("DATABASE_URL")
    if not raw:
        raise RuntimeError("DATABASE_URL es obligatoria; Whale requiere PostgreSQL también en desarrollo y pruebas")
    parsed = urlsplit(raw)
    scheme = parsed.scheme.lower()
    if scheme in {"postgres", "postgresql", "postgresql+psycopg", "postgresql+asyncpg"}:
        query = parse_qs(parsed.query)
        options = {}
        # Preserve supported libpq connection options already present in the URL.
        for key in ("sslmode", "sslrootcert", "sslcert", "sslkey", "application_name",
                    "target_session_attrs", "channel_binding", "gssencmode", "keepalives",
                    "keepalives_idle", "keepalives_interval", "keepalives_count", "tcp_user_timeout"):
            if key in query: options[key] = query[key][0]
        if "connect_timeout" in query:
            options["connect_timeout"] = int(query["connect_timeout"][0])
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(parsed.path.lstrip("/")),
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "",
            "PORT": parsed.port or "",
            "CONN_MAX_AGE": 60,
            "OPTIONS": options,
        }
    raise RuntimeError("DATABASE_URL debe usar PostgreSQL (postgres:// o postgresql://)")

DATABASES = {"default": _database_config()}
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
AUTH_USER_MODEL = "whale.User"
AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "es-ar"

STATIC_URL = "/"
STATIC_ROOT = BASE_DIR / "staticfiles"
WHITENOISE_ROOT = BASE_DIR / "static"
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_MAX_AGE = 31536000

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["whale.authentication.LegacyCompatibleJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "UNAUTHENTICATED_USER": None,
}

TURNSTILE_SECRET_KEY = os.getenv("TURNSTILE_SECRET_KEY")
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Django native CSP; Turnstile requires its challenge origin.
    SECURE_CSP = {
        "default-src": ["'self'"],
        "script-src": ["'self'", "https://challenges.cloudflare.com"],
        "frame-src": ["https://challenges.cloudflare.com"],
        "connect-src": ["'self'", "https://challenges.cloudflare.com"],
        "img-src": ["'self'", "data:", "https:"],
        "media-src": ["'self'", "https:"],
        "style-src": ["'self'", "'unsafe-inline'"],
        "font-src": ["'self'", "data:"],
        "object-src": ["'none'"],
        "base-uri": ["'self'"],
        "form-action": ["'self'"],
        "frame-ancestors": ["'none'"],
    }

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]
