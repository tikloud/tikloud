"""Keystone session lifecycle middleware.

The Django session only proves that the browser authenticated once. This
middleware keeps it aligned with Keystone: an expired or revoked token ends
the local session, while a Keystone outage fails open for availability.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from django.conf import settings
from django.contrib.auth import logout as auth_logout
from django.http import HttpRequest, HttpResponseBase
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.http import urlencode

from . import keystone

logger = logging.getLogger(__name__)


def _login_redirect(request: HttpRequest) -> HttpResponseBase:
    login_url = str(settings.LOGIN_URL)
    if request.path == login_url:
        return redirect(login_url)
    return redirect(f"{login_url}?{urlencode({'next': request.get_full_path()})}")


class KeystoneSessionMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponseBase:
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return self.get_response(request)

        stored = keystone.get_stored_session(request)
        if stored is None:
            # Sessions created without a Keystone exchange (tests, local admin
            # tooling) have nothing to validate and must keep working.
            return self.get_response(request)

        now = timezone.now()
        if stored.is_expired(now):
            logger.info("Keystone token expired for %s; ending the session", stored.username)
            auth_logout(request)
            return _login_redirect(request)

        if stored.needs_revalidation(now):
            try:
                refreshed = keystone.validate_token(stored.token)
            except keystone.InvalidCredentials:
                logger.info(
                    "Keystone rejected the token for %s; ending the session",
                    stored.username,
                )
                auth_logout(request)
                return _login_redirect(request)
            except keystone.KeystoneUnavailable:
                # Availability over strictness: a brief Keystone outage must
                # not sign everybody out. The next request retries.
                logger.warning(
                    "Could not revalidate the Keystone token for %s; keeping the session",
                    stored.username,
                )
            else:
                keystone.store_session(request, refreshed)

        return self.get_response(request)
