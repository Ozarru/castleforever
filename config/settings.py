import os
import dj_database_url
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name, default=""):
    return os.environ.get(name, default).strip()


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


# Load variables from a local .env file (if present) without extra dependencies.
_env_path = BASE_DIR / ".env"
if _env_path.exists():
    with _env_path.open(encoding="utf-8") as _env_file:
        for _line in _env_file:
            _line = _line.strip()
            if not _line or _line.startswith("#") or "=" not in _line:
                continue
            _key, _value = _line.split("=", 1)
            _key = _key.strip()
            _value = _value.strip().strip('"').strip("'")
            os.environ.setdefault(_key, _value)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-change-before-deployment")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# --- Public site / SEO ------------------------------------------------------
# SITE_URL is the single trusted origin used for canonical URLs, OG tags,
# sitemap entries and structured data. Override with DJANGO_SITE_URL per env.
SITE_URL = _env("DJANGO_SITE_URL", "https://www.castleforever.com").rstrip("/")
SITE_NAME = _env("DJANGO_SITE_NAME", "CastleForever")
SITE_EMAIL = _env("DJANGO_SITE_EMAIL", "hello@castleforever.com")
SITE_PHONE = _env("DJANGO_SITE_PHONE", "+33 0 11 22 33 44")

# Optional public social profiles. Empty values are hidden in the footer and
# omitted from the Organization schema, so no dead "#" links are published.
SITE_SOCIALS = [
    {"label": "Instagram", "url": _env("DJANGO_INSTAGRAM_URL")},
    {"label": "TikTok", "url": _env("DJANGO_TIKTOK_URL")},
    {"label": "Pinterest", "url": _env("DJANGO_PINTEREST_URL")},
]
SITE_SOCIALS = [item for item in SITE_SOCIALS if item["url"]]

# Optional tracking IDs. Nothing is emitted until these are configured.
GOOGLE_SITE_VERIFICATION = _env("GOOGLE_SITE_VERIFICATION")
GOOGLE_ANALYTICS_ID = _env("GOOGLE_ANALYTICS_ID")
GOOGLE_TAG_MANAGER_ID = _env("GOOGLE_TAG_MANAGER_ID")
GOOGLE_ADS_ID = _env("GOOGLE_ADS_ID")
GOOGLE_ADS_CONVERSION_LABEL = _env("GOOGLE_ADS_CONVERSION_LABEL")
GOOGLE_ADS_CONVERSION_VALUE = _env("GOOGLE_ADS_CONVERSION_VALUE", "0")
GOOGLE_ADS_CONVERSION_CURRENCY = _env("GOOGLE_ADS_CONVERSION_CURRENCY", "EUR")

# Consent Mode v2. The banner is shown only when a tracking ID is configured.
# Set DJANGO_CONSENT_BANNER=0 for regions where consent is not required.
CONSENT_BANNER = _env_bool("DJANGO_CONSENT_BANNER", True)

# Keep staging and local environments out of the index by default.
NOINDEX = _env_bool("DJANGO_NOINDEX", DEBUG)

# Seasonal public-site overlays: "auto" infers Christmas/Easter from the date.
# Use "christmas", "easter" to preview a theme, or "off" to disable it.
SEASONAL_THEME = _env("DJANGO_SEASONAL_THEME", "auto").lower()

# Render.com injects the public hostname of the service.
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Support exposing the dev server through an ngrok tunnel.
CSRF_TRUSTED_ORIGINS = []
NGROK_URL = os.environ.get("NGROK_URL", "").strip()
if NGROK_URL:
    from urllib.parse import urlparse

    _parsed = urlparse(NGROK_URL if "://" in NGROK_URL else "https://" + NGROK_URL)
    if _parsed.hostname and _parsed.hostname not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_parsed.hostname)
    CSRF_TRUSTED_ORIGINS.append(NGROK_URL.rstrip("/"))

# Render.com (and other) trusted origins from env or derived from the public hostname.
_extra_csrf = os.environ.get("CSRF_TRUSTED_ORIGINS", "").strip()
if _extra_csrf:
    CSRF_TRUSTED_ORIGINS.extend([o.strip() for o in _extra_csrf.split(",") if o.strip()])
if RENDER_EXTERNAL_HOSTNAME:
    _render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if _render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_render_origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts", "catalog", "core", "base",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.CanonicalHostRedirectMiddleware",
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
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "core.context_processors.static_versions",
        "core.context_processors.dashboard_notifications",
        "core.context_processors.seo",
        "core.context_processors.tracking",
        "core.seasons.seasonal_theme",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "accounts.backends.EmailBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en"
LANGUAGES = [
    ("en", "English"),
    ("fr", "Français"),
    ("it", "Italiano"),
    ("es", "Español"),
    ("de", "Deutsch"),
    ("pt", "Português"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = BASE_DIR / "media"

# WhiteNoise gives manifest-hashed assets a 10-year immutable cache by default;
# give the few unhashed fallbacks a useful cache lifetime as well.
WHITENOISE_MAX_AGE = 86400

# --- Uploaded media storage -------------------------------------------------
# Static assets stay on local disk (WhiteNoise/Nginx). Uploaded media is served
# from an S3-compatible bucket when USE_S3_MEDIA=1, and from local disk
# otherwise (development default).
USE_S3_MEDIA = _env_bool("USE_S3_MEDIA", False)

S3_BUCKET_NAME = _env("S3_BUCKET_NAME")
S3_ACCESS_KEY_ID = _env("S3_ACCESS_KEY_ID")
S3_SECRET_ACCESS_KEY = _env("S3_SECRET_ACCESS_KEY")
S3_REGION_NAME = _env("S3_REGION_NAME")
S3_ENDPOINT_URL = _env("S3_ENDPOINT_URL")
S3_CUSTOM_DOMAIN = _env("S3_CUSTOM_DOMAIN")
S3_LOCATION = _env("S3_LOCATION", "media")
S3_QUERYSTRING_AUTH = _env_bool("S3_QUERYSTRING_AUTH", False)
S3_DEFAULT_ACL = _env("S3_DEFAULT_ACL")

if USE_S3_MEDIA:
    if not S3_BUCKET_NAME:
        raise ImproperlyConfigured("USE_S3_MEDIA=1 requires S3_BUCKET_NAME")
    if bool(S3_ACCESS_KEY_ID) != bool(S3_SECRET_ACCESS_KEY):
        raise ImproperlyConfigured(
            "S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY must both be set, or neither "
            "(rely on an IAM instance role)."
        )

    _s3_options = {
        "bucket_name": S3_BUCKET_NAME,
        "location": S3_LOCATION,
        "default_acl": S3_DEFAULT_ACL or None,
        "querystring_auth": S3_QUERYSTRING_AUTH,
        "file_overwrite": _env_bool("S3_FILE_OVERWRITE", False),
        "object_parameters": {"CacheControl": "public, max-age=86400"},
    }
    if S3_ACCESS_KEY_ID:
        _s3_options["access_key"] = S3_ACCESS_KEY_ID
        _s3_options["secret_key"] = S3_SECRET_ACCESS_KEY
    if S3_REGION_NAME:
        _s3_options["region_name"] = S3_REGION_NAME
    if S3_ENDPOINT_URL:
        _s3_options["endpoint_url"] = S3_ENDPOINT_URL
    if S3_CUSTOM_DOMAIN:
        _s3_options["custom_domain"] = S3_CUSTOM_DOMAIN

    MEDIA_URL = f"https://{S3_CUSTOM_DOMAIN}/" if S3_CUSTOM_DOMAIN else "/media/"
    _default_storage = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": _s3_options,
    }
else:
    MEDIA_URL = "/media/"
    _default_storage = {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": str(MEDIA_ROOT), "base_url": MEDIA_URL},
    }

# Manifest hashing is for deployment. In development it can serve a stale
# hashed stylesheet after CSS edits, so use the unhashed static storage there.
_staticfiles_backend = (
    "whitenoise.storage.CompressedStaticFilesStorage"
    if DEBUG
    else "whitenoise.storage.CompressedManifestStaticFilesStorage"
)

STORAGES = {
    "default": _default_storage,
    "staticfiles": {
        "BACKEND": _staticfiles_backend,
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "base:home"
LOGOUT_REDIRECT_URL = "base:home"

if not DEBUG:
    if SECRET_KEY == "dev-only-change-before-deployment":
        raise RuntimeError("Set DJANGO_SECRET_KEY before deploying")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = _env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    USE_X_FORWARDED_HOST = True
    SECURE_HSTS_SECONDS = int(_env("DJANGO_HSTS_SECONDS", "31536000"))
    if SECURE_HSTS_SECONDS:
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True

# Log to stdout/stderr so systemd/journald (or the container runtime) can collect it.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {"format": "{levelname} {asctime} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"},
    },
    "root": {"handlers": ["console"], "level": _env("DJANGO_LOG_LEVEL", "INFO")},
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": _env("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
    },
}
