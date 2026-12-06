"""SEO template tags."""

from __future__ import annotations

import json
from typing import Any

from django import template
from django.utils.encoding import force_str
from django.utils.safestring import SafeString, mark_safe

register = template.Library()


def _json_default(value: Any) -> str:
    """Resolve lazy translation proxies before JSON serialization."""
    return force_str(value)


@register.simple_tag
def json_ld(data: Any) -> SafeString:
    """Render a JSON-LD script block with script-breaking characters escaped."""

    payload = json.dumps(data, ensure_ascii=False, default=_json_default)
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return mark_safe(f'<script type="application/ld+json">{payload}</script>')
