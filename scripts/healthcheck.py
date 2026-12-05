"""Container health check.

Calls ``/healthz`` over loopback using a ``Host`` header that is guaranteed to
be in ``ALLOWED_HOSTS``. Uses only the standard library because the runtime
image does not ship curl.
"""

import http.client
import os
import sys


def main() -> int:
    bind = os.environ.get("GUNICORN_BIND", "0.0.0.0:8000")
    try:
        port = int(bind.rsplit(":", 1)[1])
    except IndexError, ValueError:
        port = 8000

    hosts = [
        host.strip()
        for host in os.environ.get("ALLOWED_HOSTS", "localhost").split(",")
        if host.strip()
    ]
    host = hosts[0].lstrip(".") if hosts else "localhost"
    if host == "*":
        host = "localhost"

    try:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            connection.request(
                "GET",
                "/healthz",
                headers={"Host": host, "X-Forwarded-Proto": "https"},
            )
            return 0 if connection.getresponse().status == 200 else 1
        finally:
            connection.close()
    except OSError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
