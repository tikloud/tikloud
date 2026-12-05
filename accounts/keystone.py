"""OpenStack Keystone v3 client used for authentication and token handling.

Only :mod:`keystoneauth1` talks to Keystone. Passwords are used for the
password exchange and never logged or persisted. Tokens are kept in the Django
session server-side and are never exposed to the browser.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from django.conf import settings
from django.http import HttpRequest
from django.utils import timezone
from keystoneauth1 import exceptions as ks_exceptions
from keystoneauth1 import session as ks_session
from keystoneauth1.identity import v3
from keystoneauth1.plugin import BaseAuthPlugin

logger = logging.getLogger(__name__)

SESSION_KEY = "keystone_session"

# Statuses Keystone uses for a token that is unknown, expired, or revoked.
_INVALID_TOKEN_STATUSES = frozenset({401, 404})


class KeystoneError(Exception):
    """Base class for identity errors surfaced to the login flow."""


class InvalidCredentials(KeystoneError):
    """The username/password pair or the token was rejected by Keystone."""


class KeystoneUnavailable(KeystoneError):
    """Keystone could not be reached or returned an unusable response."""


@dataclass(frozen=True)
class KeystoneSession:
    """The subset of a Keystone token tikloud keeps for a logged-in user."""

    token: str
    user_id: str
    username: str
    user_domain_id: str
    user_domain_name: str
    email: str
    display_name: str
    project_id: str | None
    project_name: str | None
    roles: frozenset[str]
    expires_at: datetime
    validated_at: datetime

    @property
    def sorted_roles(self) -> list[str]:
        """Return roles in a stable order for display."""
        return sorted(self.roles)

    def is_expired(self, now: datetime | None = None) -> bool:
        return self.expires_at <= (now or timezone.now())

    def needs_revalidation(self, now: datetime | None = None) -> bool:
        current = now or timezone.now()
        age = (current - self.validated_at).total_seconds()
        return age >= settings.KEYSTONE_VALIDATE_INTERVAL


def auth_url() -> str:
    """Return the configured Keystone auth URL without a trailing slash."""
    return settings.KEYSTONE_AUTH_URL.rstrip("/")


def _session(auth: BaseAuthPlugin | None = None) -> ks_session.Session:
    return ks_session.Session(
        auth=auth,
        timeout=settings.KEYSTONE_TIMEOUT,
        verify=settings.KEYSTONE_VERIFY_TLS,
        connect_retries=settings.KEYSTONE_CONNECT_RETRIES,
    )


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse_datetime(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise KeystoneUnavailable("Keystone returned a token without an expiry.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise KeystoneUnavailable("Keystone returned an invalid token expiry.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _role_names(value: Any) -> frozenset[str]:
    if not isinstance(value, list):
        return frozenset()
    names: set[str] = set()
    for role in value:
        role_data = _as_mapping(role)
        name = role_data.get("name")
        if isinstance(name, str) and name:
            names.add(name)
    return frozenset(names)


def _from_token_body(body: Mapping[str, Any], token: str) -> KeystoneSession:
    user = _as_mapping(body.get("user"))
    domain = _as_mapping(user.get("domain"))
    project = _as_mapping(body.get("project"))
    user_id = user.get("id")
    username = user.get("name")
    if not isinstance(user_id, str) or not user_id:
        raise KeystoneUnavailable("Keystone returned a token without a user id.")

    return KeystoneSession(
        token=token,
        user_id=user_id,
        username=username if isinstance(username, str) else "",
        user_domain_id=str(domain.get("id") or ""),
        user_domain_name=str(domain.get("name") or ""),
        email=str(user.get("email") or ""),
        display_name=str(user.get("description") or username or ""),
        project_id=project.get("id") if isinstance(project.get("id"), str) else None,
        project_name=(project.get("name") if isinstance(project.get("name"), str) else None),
        roles=_role_names(body.get("roles")),
        expires_at=_parse_datetime(body.get("expires_at")),
        validated_at=timezone.now(),
    )


def session_for_token(token: str) -> ks_session.Session:
    """Build a Keystone session that authenticates downstream calls with ``token``."""
    return _session(v3.Token(auth_url=auth_url(), token=token))


def _from_access(access: Any, token: str) -> KeystoneSession:
    expires = access.expires
    if expires is None:
        raise KeystoneUnavailable("Keystone returned a token without an expiry.")
    if token:
        auth_token = token
    else:
        value = access.auth_token
        auth_token = value if isinstance(value, str) else ""
    if not auth_token:
        raise KeystoneUnavailable("Keystone returned an empty token.")

    roles = access.role_names
    return KeystoneSession(
        token=auth_token,
        user_id=str(access.user_id),
        username=str(access.username or ""),
        user_domain_id=str(access.user_domain_id or ""),
        user_domain_name=str(access.user_domain_name or ""),
        email="",
        display_name=str(access.username or ""),
        project_id=access.project_id,
        project_name=access.project_name,
        roles=frozenset(roles) if roles else frozenset(),
        expires_at=expires if expires.tzinfo else expires.replace(tzinfo=UTC),
        validated_at=timezone.now(),
    )


def authenticate(username: str, password: str) -> KeystoneSession:
    """Authenticate a username/password pair against Keystone.

    Raises :class:`InvalidCredentials` for rejected credentials and
    :class:`KeystoneUnavailable` for transport or server failures.
    """
    if not auth_url():
        raise KeystoneUnavailable("Keystone is not configured.")

    plugin = v3.Password(
        auth_url=auth_url(),
        username=username,
        password=password,
        user_domain_name=settings.KEYSTONE_USER_DOMAIN,
        project_name=settings.KEYSTONE_PROJECT or None,
        project_domain_name=settings.KEYSTONE_PROJECT_DOMAIN or None,
    )
    client = _session(plugin)

    try:
        access = plugin.get_access(client)
    except ks_exceptions.Unauthorized as exc:
        raise InvalidCredentials("Invalid username or password.") from exc
    except (
        ks_exceptions.ConnectFailure,
        ks_exceptions.DiscoveryFailure,
        ks_exceptions.RetriableConnectionFailure,
        ks_exceptions.HttpError,
        ks_exceptions.ClientException,
    ) as exc:
        raise KeystoneUnavailable("The identity service is unavailable.") from exc

    return _from_access(access, token="")


def validate_token(token: str) -> KeystoneSession:
    """Validate a token with ``GET /v3/auth/tokens``.

    ``identity.v3.Token.get_access()`` would perform a token exchange with a
    POST, which is not what a session check needs. A raw GET is cheap, does not
    mint a new token, and distinguishes an invalid token from an outage.
    """
    if not auth_url():
        raise KeystoneUnavailable("Keystone is not configured.")

    headers = {
        "X-Auth-Token": token,
        "X-Subject-Token": token,
        "Accept": "application/json",
    }
    try:
        response = _session().get(f"{auth_url()}/auth/tokens", headers=headers, authenticated=False)
    except (ks_exceptions.Unauthorized, ks_exceptions.NotFound) as exc:
        raise InvalidCredentials("The Keystone token is invalid or expired.") from exc
    except ks_exceptions.HttpError as exc:
        raise KeystoneUnavailable(f"The identity service returned HTTP {exc.http_status}.") from exc
    except ks_exceptions.ClientException as exc:
        raise KeystoneUnavailable("The identity service is unavailable.") from exc

    if response.status_code in _INVALID_TOKEN_STATUSES:
        raise InvalidCredentials("The Keystone token is invalid or expired.")
    if response.status_code >= 400:
        raise KeystoneUnavailable(f"The identity service returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise KeystoneUnavailable("The identity service returned invalid JSON.") from exc
    body = _as_mapping(payload).get("token")
    return _from_token_body(_as_mapping(body), token=token)


def revoke_token(token: str) -> bool:
    """Best-effort revocation of a token at logout. Never raises network errors."""
    if not token or not auth_url():
        return False

    headers = {"X-Auth-Token": token, "X-Subject-Token": token}
    try:
        response = _session().delete(
            f"{auth_url()}/auth/tokens", headers=headers, authenticated=False
        )
    except ks_exceptions.NotFound:
        return True
    except ks_exceptions.HttpError as exc:
        logger.warning(
            "Keystone token revocation returned HTTP %s; ending the local session anyway",
            exc.http_status,
        )
        return False
    except ks_exceptions.ClientException:
        logger.warning("Keystone token revocation failed; ending the local session anyway")
        return False

    if response.status_code == 404:
        return True
    if response.status_code >= 400:
        logger.warning(
            "Keystone token revocation returned HTTP %s; ending the local session anyway",
            response.status_code,
        )
        return False
    return True


def session_to_dict(keystone_session: KeystoneSession) -> dict[str, Any]:
    """Serialize a session for storage in the Django session (JSON-safe)."""
    return {
        "token": keystone_session.token,
        "user_id": keystone_session.user_id,
        "username": keystone_session.username,
        "user_domain_id": keystone_session.user_domain_id,
        "user_domain_name": keystone_session.user_domain_name,
        "email": keystone_session.email,
        "display_name": keystone_session.display_name,
        "project_id": keystone_session.project_id,
        "project_name": keystone_session.project_name,
        "roles": sorted(keystone_session.roles),
        "expires_at": keystone_session.expires_at.isoformat(),
        "validated_at": keystone_session.validated_at.isoformat(),
    }


def session_from_dict(value: Any) -> KeystoneSession | None:
    """Rebuild a session from the Django session, or return ``None``."""
    data = _as_mapping(value)
    token = data.get("token")
    if not isinstance(token, str) or not token:
        return None

    roles = data.get("roles")
    role_names = (
        frozenset(str(role) for role in roles if isinstance(role, str))
        if isinstance(roles, list)
        else frozenset()
    )
    try:
        return KeystoneSession(
            token=token,
            user_id=str(data.get("user_id") or ""),
            username=str(data.get("username") or ""),
            user_domain_id=str(data.get("user_domain_id") or ""),
            user_domain_name=str(data.get("user_domain_name") or ""),
            email=str(data.get("email") or ""),
            display_name=str(data.get("display_name") or ""),
            project_id=str(data["project_id"]) if data.get("project_id") else None,
            project_name=(str(data["project_name"]) if data.get("project_name") else None),
            roles=role_names,
            expires_at=_parse_datetime(data.get("expires_at")),
            validated_at=_parse_datetime(data.get("validated_at")),
        )
    except KeystoneUnavailable:
        logger.warning("Discarding an unreadable Keystone session from the Django session")
        return None


def store_session(request: HttpRequest, keystone_session: KeystoneSession) -> None:
    request.session[SESSION_KEY] = session_to_dict(keystone_session)


def get_stored_session(request: HttpRequest) -> KeystoneSession | None:
    return session_from_dict(request.session.get(SESSION_KEY))
