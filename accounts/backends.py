"""Keystone authentication backend.

The backend deliberately overrides ``authenticate`` completely: there is no
local password check, no ``check_password`` call, and no fallback path.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, cast

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import Group
from django.http import HttpRequest

from . import keystone
from .models import User

logger = logging.getLogger(__name__)


def _mapped_groups(roles: frozenset[str]) -> set[str]:
    """Translate Keystone role names to local group names."""
    mapping = settings.KEYSTONE_ROLE_MAP
    names: set[str] = set()
    for role in roles:
        names.update(mapping.get(role, [role]))
    return names


def _identity_defaults(session: keystone.KeystoneSession) -> dict[str, Any]:
    roles = set(session.roles)
    return {
        "username": session.username,
        "domain_id": session.user_domain_id,
        "domain_name": session.user_domain_name or settings.KEYSTONE_USER_DOMAIN,
        "email": session.email,
        "display_name": session.display_name,
        "is_staff": bool(roles & set(settings.KEYSTONE_STAFF_ROLES)),
        "is_superuser": bool(roles & set(settings.KEYSTONE_SUPERUSER_ROLES)),
    }


class KeystoneBackend(ModelBackend):
    """Authenticate users against OpenStack Keystone v3."""

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> User | None:
        if not username or not password:
            return None

        try:
            session = keystone.authenticate(username=username, password=password)
        except keystone.InvalidCredentials:
            return None

        try:
            user_id = uuid.UUID(session.user_id)
        except ValueError, AttributeError:
            logger.warning("Keystone returned a non-UUID user id; refusing to create a user")
            return None

        user, created = User.objects.update_or_create(
            id=user_id,
            defaults=_identity_defaults(session),
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])

        groups = [
            Group.objects.get_or_create(name=name)[0]
            for name in sorted(_mapped_groups(session.roles))
        ]
        user.groups.set(groups)

        if request is not None:
            # ``login()`` cycles the session key but preserves its contents, so
            # the token survives the web login and the admin login alike.
            keystone.store_session(request, session)

        logger.info(
            "Keystone login succeeded for user %s (domain %s)",
            user.username,
            user.domain_name,
        )
        return cast(User, user)

    def get_user(self, user_id: Any) -> User | None:
        return super().get_user(user_id)
