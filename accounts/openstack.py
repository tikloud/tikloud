"""Downstream OpenStack API helpers backed by the user's Keystone token.

The password exchanged at login is never stored. Every call uses the token in
the Django session, so authorization is always evaluated by OpenStack for the
signed-in user and project.
"""

from __future__ import annotations

from typing import Any

import requests
from django.conf import settings
from django.http import HttpRequest
from keystoneauth1 import exceptions as ks_exceptions
from keystoneauth1 import session as ks_session

from . import keystone


class OpenStackError(Exception):
    """A downstream call could not be prepared."""


def get_service_session(request: HttpRequest) -> ks_session.Session:
    """Return a ``keystoneauth1`` session for the current user's token."""
    stored = keystone.get_stored_session(request)
    if stored is None:
        raise OpenStackError("No Keystone session is available for this request.")
    return keystone.session_for_token(stored.token)


def _endpoint(
    client: ks_session.Session,
    service_type: str,
    interface: str | None = None,
    region: str | None = None,
) -> str:
    try:
        endpoint = client.get_endpoint(
            service_type=service_type,
            interface=interface or settings.KEYSTONE_INTERFACE,
            region_name=region or settings.KEYSTONE_REGION or None,
        )
    except (ks_exceptions.EndpointNotFound, ks_exceptions.CatalogException) as exc:
        raise OpenStackError(
            f"No {service_type!r} endpoint is available in the Keystone catalog."
        ) from exc
    if not endpoint:
        raise OpenStackError(f"No {service_type!r} endpoint is available in the Keystone catalog.")
    return endpoint


def get_endpoint(
    request: HttpRequest,
    service_type: str,
    interface: str | None = None,
    region: str | None = None,
) -> str:
    """Resolve a service endpoint from the user's token catalog."""
    return _endpoint(get_service_session(request), service_type, interface, region)


def request(
    request: HttpRequest,
    method: str,
    service_type: str,
    path: str,
    **kwargs: Any,
) -> requests.Response:
    """Call a downstream OpenStack API using the current user's token."""
    client = get_service_session(request)
    endpoint = _endpoint(client, service_type).rstrip("/")
    url = f"{endpoint}/{path.lstrip('/')}"
    return client.request(url, method, authenticated=True, **kwargs)
