"""Settings used by the test suite."""

from .local import *  # noqa: F403

DEBUG = False

# Deterministic canonical origin for SEO assertions.
SITE_URL = "https://tikloud.test"

# Tests never reach a real identity service; individual tests mock the
# keystoneauth1 HTTP calls with ``responses``.
KEYSTONE_AUTH_URL = "https://keystone.example.com/v3"
AXES_ENABLED = False

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    },
}
