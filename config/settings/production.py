"""Production settings.

Everything security-sensitive is required from the environment rather than
defaulted, so a misconfigured deployment fails fast at startup.
"""

import sentry_sdk
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False

if SECRET_KEY.startswith("django-insecure"):  # noqa: F405
    raise ImproperlyConfigured("SECRET_KEY must be set to a strong, unique value in production.")

# Keystone is the only identity provider. Fail fast rather than starting an
# application nobody can sign in to, and never downgrade transport security.
if not KEYSTONE_AUTH_URL:  # noqa: F405
    raise ImproperlyConfigured("KEYSTONE_AUTH_URL must be set in production.")
if not KEYSTONE_AUTH_URL.startswith("https://"):  # noqa: F405
    raise ImproperlyConfigured("KEYSTONE_AUTH_URL must use https:// in production.")
if not KEYSTONE_VERIFY_TLS:  # noqa: F405
    raise ImproperlyConfigured("KEYSTONE_VERIFY_TLS must be true in production.")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")  # noqa: F405
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])  # noqa: F405

if not SITE_URL.startswith("https://"):  # noqa: F405
    raise ImproperlyConfigured("SITE_URL must use https:// in production.")

DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)  # noqa: F405
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True  # noqa: F405

# HTTPS / transport security
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)  # noqa: F405
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# Cookies
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
LANGUAGE_COOKIE_SECURE = True

# Static files served by WhiteNoise with content-hashed names for cache busting.
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")  # noqa: F405
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Email delivery over SMTP.
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": env("EMAIL_HOST", default="localhost"),  # noqa: F405
            "port": env.int("EMAIL_PORT", default=25),  # noqa: F405
            "username": env("EMAIL_HOST_USER", default=""),  # noqa: F405
            "password": env("EMAIL_HOST_PASSWORD", default=""),  # noqa: F405
            "use_tls": env.bool("EMAIL_USE_TLS", default=True),  # noqa: F405
        },
    },
}

# Error reporting. Sentry is opt-in: without SENTRY_DSN nothing is initialised.
# As of sentry-sdk 3.x the former ``send_default_pii=False`` option is expressed
# through ``data_collection``: disable user identity, cookies, headers, bodies,
# and query strings so no personally identifiable data is sent.
SENTRY_DSN = env("SENTRY_DSN", default="")  # noqa: F405
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=env("SENTRY_ENVIRONMENT", default="production"),  # noqa: F405
        release=env("SENTRY_RELEASE", default=None),  # noqa: F405
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
        },
        traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.0),  # noqa: F405
    )
