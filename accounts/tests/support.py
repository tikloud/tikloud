"""Fixtures shared by the accounts tests."""

from __future__ import annotations

from typing import Any

import responses
from django.conf import settings

ALICE_ID = "3f2504e0-4f89-11d3-9a0c-0305e82c3301"
BOB_ID = "9c858901-8a57-4791-81fe-4c455b099bc9"
PROJECT_ID = "11111111-1111-4111-8111-111111111111"
TOKEN = "sekr1t-token-value"


def auth_url() -> str:
    return f"{settings.KEYSTONE_AUTH_URL}/auth/tokens"


def token_body(
    *,
    username: str = "alice",
    user_id: str = ALICE_ID,
    domain_id: str = "default",
    domain_name: str = "Default",
    roles: tuple[str, ...] = ("member",),
    project_name: str = "demo",
    expires_at: str = "2099-01-01T00:00:00.000000Z",
    catalog: bool = False,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "token": {
            "methods": ["password"],
            "user": {
                "id": user_id,
                "name": username,
                "description": f"{username.title()} Example",
                "email": f"{username}@example.com",
                "domain": {"id": domain_id, "name": domain_name},
            },
            "project": {
                "id": PROJECT_ID,
                "name": project_name,
                "domain": {"id": domain_id, "name": domain_name},
            },
            "roles": [{"id": f"role-{name}", "name": name} for name in roles],
            "issued_at": "2026-01-01T00:00:00.000000Z",
            "expires_at": expires_at,
        }
    }
    if catalog:
        body["token"]["catalog"] = [
            {
                "type": "compute",
                "name": "nova",
                "endpoints": [
                    {
                        "interface": "public",
                        "region": "RegionOne",
                        "region_id": "RegionOne",
                        "url": "https://compute.example.com/v2.1",
                        "id": "endpoint-compute",
                    },
                    {
                        "interface": "internal",
                        "region": "RegionOne",
                        "region_id": "RegionOne",
                        "url": "https://compute.internal.example.com/v2.1",
                        "id": "endpoint-compute-internal",
                    },
                ],
            }
        ]
    return body


def add_password_auth(
    *,
    username: str = "alice",
    status: int = 201,
    token: str = TOKEN,
    **body_kwargs: Any,
) -> None:
    responses.add(
        responses.POST,
        auth_url(),
        json=token_body(username=username, **body_kwargs),
        status=status,
        headers={"X-Subject-Token": token},
    )


def add_token_validation(
    *,
    token: str = TOKEN,
    status: int = 200,
    **body_kwargs: Any,
) -> None:
    responses.add(
        responses.GET,
        auth_url(),
        json=token_body(**body_kwargs),
        status=status,
        headers={"X-Subject-Token": token},
    )
