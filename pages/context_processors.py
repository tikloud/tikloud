"""Template context shared by every server-rendered page."""

from __future__ import annotations

from django.conf import settings
from django.http import HttpRequest
from django.templatetags.static import static
from django.utils.translation import get_language

# Open Graph locales use language_TERRITORY, unlike Django's URL language codes.
OG_LOCALES = {"en": "en_US", "fr": "fr_FR"}


def site_metadata(request: HttpRequest) -> dict[str, str | list[str]]:
    """Expose the canonical site identity and absolute asset URLs.

    ``request.path`` deliberately excludes the query string so filtered or
    tracking URLs never become canonical.
    """

    language_code = get_language() or settings.LANGUAGE_CODE
    alternates = [
        OG_LOCALES.get(code, code)
        for code, _language_name in settings.LANGUAGES
        if code != language_code
    ]
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_URL": settings.SITE_URL,
        "canonical_url": f"{settings.SITE_URL}{request.path}",
        "og_image_url": f"{settings.SITE_URL}{static('og/ti-kloud.png')}",
        "og_locale": OG_LOCALES.get(language_code, language_code),
        "og_locale_alternates": alternates,
    }
