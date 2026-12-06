"""Schema.org JSON-LD builders for the marketing site."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.functional import Promise
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from .content import FAQItem

GITHUB_URL = "https://github.com/tikloud/tikloud"
LICENSE_URL = f"{GITHUB_URL}/blob/main/LICENSE"


def build_home_structured_data(faq_items: Sequence[FAQItem]) -> dict[str, Any]:
    site_url = settings.SITE_URL
    language_code = get_language() or settings.LANGUAGE_CODE
    home_url = f"{site_url}{reverse('pages:home')}"
    organization_id = f"{site_url}/#organization"
    website_id = f"{site_url}/#website"

    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": organization_id,
                "name": settings.SITE_NAME,
                "url": home_url,
                "logo": f"{site_url}{static('og/logo.png')}",
                "sameAs": [GITHUB_URL],
            },
            {
                "@type": "WebSite",
                "@id": website_id,
                "url": home_url,
                "name": settings.SITE_NAME,
                "inLanguage": language_code,
                "publisher": {"@id": organization_id},
            },
            {
                "@type": "SoftwareApplication",
                "name": settings.SITE_NAME,
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "Web",
                "url": home_url,
                "description": _(
                    "Open-source platform as a service for deploying web applications "
                    "from Git, with preview environments and self-hosting."
                ),
                "codeRepository": GITHUB_URL,
                "license": LICENSE_URL,
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": item.question,
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": item.answer,
                        },
                    }
                    for item in faq_items
                ],
            },
        ],
    }


def build_breadcrumb_structured_data(name: str | Promise, path: str) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": settings.SITE_NAME,
                "item": f"{settings.SITE_URL}/",
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": name,
                "item": f"{settings.SITE_URL}{path}",
            },
        ],
    }
