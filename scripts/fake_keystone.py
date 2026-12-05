#!/usr/bin/env python3
"""Development-only fake OpenStack Keystone v3 identity server.

This exists so a workstation can exercise the real login flow without a cloud.
It only implements ``/v3/auth/tokens`` and speaks plain HTTP on loopback.

It cannot be used in production: ``config.settings.production`` requires an
``https://`` ``KEYSTONE_AUTH_URL`` with ``KEYSTONE_VERIFY_TLS=true``, and this
server deliberately has no TLS support.

Credentials (override the password with ``FAKE_KEYSTONE_PASSWORD``):

* any username, password ``password``
* usernames ``admin`` and ``cloud-admin`` receive the ``admin`` role, which the
  example role configuration maps to staff/superuser
* every other username receives the ``member`` role

Run with ``make fake-keystone`` and set
``KEYSTONE_AUTH_URL=http://127.0.0.1:5000/v3`` in ``.env``.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import uuid
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

DOMAIN_ID = "default"
DOMAIN_NAME = "Default"
PROJECT_ID = "11111111-1111-4111-8111-111111111111"
PROJECT_NAME = "demo"
DEFAULT_PASSWORD = "password"

# token -> (body, expires_at)
_TOKENS: dict[str, tuple[dict[str, Any], datetime]] = {}


def _password() -> str:
    return os.environ.get("FAKE_KEYSTONE_PASSWORD", DEFAULT_PASSWORD)


def _user_body(username: str) -> dict[str, Any]:
    return {
        "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"tikloud-fake-user:{username}")),
        "name": username,
        "description": f"{username} (fake)",
        "email": f"{username}@example.com",
        "domain": {"id": DOMAIN_ID, "name": DOMAIN_NAME},
    }


def _roles(username: str) -> list[dict[str, str]]:
    names = ["admin", "member"] if username in {"admin", "cloud-admin"} else ["member"]
    return [
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"tikloud-fake-role:{name}")),
            "name": name,
        }
        for name in names
    ]


def _token_body(username: str, ttl_seconds: int) -> tuple[dict[str, Any], datetime]:
    now = datetime.now(UTC)
    expires = now + timedelta(seconds=ttl_seconds)
    body = {
        "methods": ["password"],
        "user": _user_body(username),
        "project": {
            "id": PROJECT_ID,
            "name": PROJECT_NAME,
            "domain": {"id": DOMAIN_ID, "name": DOMAIN_NAME},
        },
        "roles": _roles(username),
        "issued_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": expires.isoformat().replace("+00:00", "Z"),
        "catalog": [
            {
                "type": "compute",
                "name": "nova",
                "endpoints": [
                    {
                        "interface": "public",
                        "region": "RegionOne",
                        "region_id": "RegionOne",
                        "url": "http://127.0.0.1:8774/v2.1",
                        "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "tikloud-fake-compute")),
                    }
                ],
            }
        ],
    }
    return body, expires


class FakeKeystoneHandler(BaseHTTPRequestHandler):
    server_version = "FakeKeystone/1.0"
    ttl_seconds = 3600

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write("fake-keystone: " + (format % args) + "\n")

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any], **headers: str) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return {}
        return payload if isinstance(payload, dict) else {}

    def _token(self) -> str:
        return self.headers.get("X-Subject-Token") or self.headers.get("X-Auth-Token") or ""

    def do_POST(self) -> None:  # noqa: N802 (HTTP method name)
        if urlparse(self.path).path.rstrip("/") != "/v3/auth/tokens":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "not found"}})
            return

        payload = self._read_json()
        auth = payload.get("auth")
        identity = auth.get("identity") if isinstance(auth, dict) else None
        password_auth = identity.get("password") if isinstance(identity, dict) else None
        user = password_auth.get("user") if isinstance(password_auth, dict) else None
        if not isinstance(user, dict):
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": {"message": "invalid credentials"}})
            return

        username = user.get("name")
        password = user.get("password")
        domain_value = user.get("domain")
        domain = domain_value if isinstance(domain_value, dict) else {}
        if (
            not isinstance(username, str)
            or not username
            or password != _password()
            or domain.get("name", DOMAIN_NAME) not in {DOMAIN_NAME, DOMAIN_ID}
        ):
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": {"message": "invalid credentials"}})
            return

        token = secrets.token_urlsafe(32)
        body, expires = _token_body(username, self.ttl_seconds)
        _TOKENS[token] = (body, expires)
        self._send_json(HTTPStatus.CREATED, {"token": body}, X_Subject_Token=token)

    def do_GET(self) -> None:  # noqa: N802
        if urlparse(self.path).path.rstrip("/") != "/v3/auth/tokens":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "not found"}})
            return
        token = self._token()
        entry = _TOKENS.get(token)
        if entry is None or entry[1] <= datetime.now(UTC):
            _TOKENS.pop(token, None)
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "token not found"}})
            return
        self._send_json(HTTPStatus.OK, {"token": entry[0]}, X_Subject_Token=token)

    def do_DELETE(self) -> None:  # noqa: N802
        if urlparse(self.path).path.rstrip("/") != "/v3/auth/tokens":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "not found"}})
            return
        if _TOKENS.pop(self._token(), None) is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "token not found"}})
            return
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Content-Length", "0")
        self.end_headers()


def main() -> int:
    if os.environ.get("DJANGO_SETTINGS_MODULE", "").endswith("production"):
        print(
            "fake-keystone is development-only and must not run with production settings",
            file=sys.stderr,
        )
        return 2

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--ttl", type=int, default=3600, help="token lifetime in seconds")
    args = parser.parse_args()

    FakeKeystoneHandler.ttl_seconds = args.ttl
    server = ThreadingHTTPServer((args.host, args.port), FakeKeystoneHandler)
    print(
        f"fake-keystone listening on http://{args.host}:{args.port}/v3 "
        f"(password: {_password()!r}, token TTL: {args.ttl}s)",
        file=sys.stderr,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
