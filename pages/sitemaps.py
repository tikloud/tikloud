"""Sitemap definitions for public, canonical marketing pages."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class CanonicalSitemap(Sitemap):  # type: ignore[type-arg]  # generic only in stubs
    """Build absolute URLs from ``SITE_URL`` rather than the request host."""

    protocol = "https"
    i18n = True
    alternates = True
    x_default = True

    def get_protocol(self, protocol: str | None = None) -> str:
        return str(urlparse(settings.SITE_URL).scheme or "https")

    def get_domain(self, site: Any = None) -> str:
        return str(urlparse(settings.SITE_URL).netloc)

    def priority(self, item: str) -> float:
        return 1.0 if item == "pages:home" else 0.3

    def changefreq(self, item: str) -> str:
        return "weekly" if item == "pages:home" else "monthly"


class StaticViewSitemap(CanonicalSitemap):
    """Named URL patterns that make up the public marketing site."""

    names = ("pages:home", "pages:privacy", "pages:terms")

    def items(self) -> list[str]:
        # Django wraps each item in ``(item, language_code)`` when ``i18n`` is
        # enabled, so return the named URL patterns here rather than pre-wrapped
        # tuples. Returning tuples would duplicate every URL per language.
        return list(self.names)

    def location(self, item: str) -> str:
        return reverse(item)


SITEMAPS = {"static": StaticViewSitemap}
