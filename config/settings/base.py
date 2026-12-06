"""Base settings shared by all environments.

Environment-specific modules (``local``, ``production``, ``test``) import
everything from here and override the relevant values.
"""

from pathlib import Path
from typing import Any

import environ
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    SECRET_KEY=(str, "django-insecure-dev-only-change-me"),
    ALLOWED_HOSTS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    DATABASE_URL=(str, "postgres://tikloud:tikloud@localhost:5432/tikloud"),
    TIME_ZONE=(str, "UTC"),
    DEFAULT_FROM_EMAIL=(str, "tikloud <noreply@localhost>"),
    SERVER_EMAIL=(str, "root@localhost"),
    KEYSTONE_TIMEOUT=(int, 10),
    KEYSTONE_CONNECT_RETRIES=(int, 1),
    KEYSTONE_VERIFY_TLS=(bool, True),
    KEYSTONE_VALIDATE_INTERVAL=(int, 300),
    AXES_ENABLED=(bool, True),
    AXES_FAILURE_LIMIT=(int, 5),
    AXES_COOLOFF_TIME=(int, 1),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# Public identity of the marketing site. SITE_URL is the canonical origin used
# for canonical links, Open Graph URLs, the sitemap, and robots.txt. Keep it
# free of a trailing slash so absolute URLs are built consistently.
SITE_NAME = "Ti Kloud"
SITE_URL = env.str("SITE_URL", default="https://tikloud.org").rstrip("/")

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "axes",
    "accounts",
    "ops",
    "pages",
]

MIDDLEWARE = [
    "config.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.KeystoneSessionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "pages.context_processors.site_metadata",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {"default": env.db()}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=0)

# Authentication
#
# Every login is validated by OpenStack Keystone. There is deliberately no
# local password backend: Keystone owns credentials and password policy.

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "accounts.backends.KeystoneBackend",
]

LOGIN_URL = reverse_lazy("accounts:login")
LOGIN_REDIRECT_URL = reverse_lazy("pages:home")
LOGOUT_REDIRECT_URL = reverse_lazy("accounts:login")

# Keystone usernames are unique per domain, not globally, so Django's
# USERNAME_FIELD uniqueness check does not apply. The backend enforces the
# domain scope and the model has a (domain_id, username) unique constraint.
SILENCED_SYSTEM_CHECKS = ["auth.W004"]

# Keystone (OpenStack identity v3). Production overrides these guards in
# ``production.py``; the empty default keeps the local checks importable.
KEYSTONE_AUTH_URL: str = env.str("KEYSTONE_AUTH_URL", default="").rstrip("/")
KEYSTONE_USER_DOMAIN: str = env.str("KEYSTONE_USER_DOMAIN", default="Default")
KEYSTONE_PROJECT: str = env.str("KEYSTONE_PROJECT", default="")
KEYSTONE_PROJECT_DOMAIN: str = env.str("KEYSTONE_PROJECT_DOMAIN", default=KEYSTONE_USER_DOMAIN)
KEYSTONE_TIMEOUT: int = env.int("KEYSTONE_TIMEOUT", default=10)
KEYSTONE_CONNECT_RETRIES: int = env.int("KEYSTONE_CONNECT_RETRIES", default=1)
KEYSTONE_VERIFY_TLS: bool = env.bool("KEYSTONE_VERIFY_TLS", default=True)
KEYSTONE_INTERFACE: str = env.str("KEYSTONE_INTERFACE", default="public")
KEYSTONE_REGION: str = env.str("KEYSTONE_REGION", default="")
KEYSTONE_VALIDATE_INTERVAL: int = env.int("KEYSTONE_VALIDATE_INTERVAL", default=300)
KEYSTONE_STAFF_ROLES: list[str] = env.list("KEYSTONE_STAFF_ROLES", default=[])
KEYSTONE_SUPERUSER_ROLES: list[str] = env.list("KEYSTONE_SUPERUSER_ROLES", default=[])
# JSON object mapping a Keystone role to one or more local group names, e.g.
# {"cloud-admin": ["Operators", "Support"]}. Unmapped roles keep their name.
KEYSTONE_ROLE_MAP: dict[str, list[str]] = env.json("KEYSTONE_ROLE_MAP", default={})

# django-axes protects all login forms, including the Django admin.
AXES_ENABLED: bool = env.bool("AXES_ENABLED", default=True)
AXES_FAILURE_LIMIT: int = env.int("AXES_FAILURE_LIMIT", default=5)
AXES_COOLOFF_TIME: int = env.int("AXES_COOLOFF_TIME", default=1)
AXES_LOCKOUT_PARAMETERS: list[list[str]] = [["ip_address", "username"]]
AXES_RESET_ON_SUCCESS = True

# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/
#
# English is the source language and the only active locale. Add a language to
# LANGUAGES and run ``make messages LANGUAGES="en <code>"`` to create its
# catalog. Non-default languages are URL-prefixed; the default language stays
# at the existing unprefixed URLs.

LANGUAGE_CODE = "en"

LANGUAGES = [
    ("en", _("English")),
    ("fr", _("Français")),
]

LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = env("TIME_ZONE")

USE_I18N = True

USE_TZ = True

LANGUAGE_COOKIE_NAME = "tikloud-language"
LANGUAGE_COOKIE_HTTPONLY = True
LANGUAGE_COOKIE_SAMESITE = "Lax"

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS: dict[str, dict[str, Any]] = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
SERVER_EMAIL = env("SERVER_EMAIL")

# Alert recipients, as a JSON list of [name, address] pairs. Example:
# ADMINS=[["Ops", "ops@example.com"]]
ADMINS = env.json("ADMINS", default=[])
MANAGERS = env.json("MANAGERS", default=[])

# Logging

LOG_FORMAT = env("LOG_FORMAT", default="plain").lower()
_console_formatter = "json" if LOG_FORMAT == "json" else "simple"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {
            "()": "config.log_filters.RequestIDFilter",
        },
    },
    "formatters": {
        "simple": {
            "format": "{levelname} {asctime} {name} [request_id={request_id}] {message}",
            "style": "{",
        },
        "json": {
            "()": "config.log_filters.JsonFormatter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": _console_formatter,
            "filters": ["request_id"],
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("LOG_LEVEL", default="INFO"),
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "keystoneauth1": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "urllib3": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
