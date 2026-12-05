"""Gunicorn configuration driven entirely by environment variables.

The container command is ``gunicorn -c gunicorn.conf.py config.wsgi:application``.
Every setting below can be overridden without rebuilding the image.
"""

import os


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return int(value)


wsgi_app: str = "config.wsgi:application"

bind: str = os.environ.get("GUNICORN_BIND", "0.0.0.0:8000")
workers: int = _env_int("GUNICORN_WORKERS", 3)
worker_class: str = os.environ.get("GUNICORN_WORKER_CLASS", "sync")
timeout: int = _env_int("GUNICORN_TIMEOUT", 60)
graceful_timeout: int = _env_int("GUNICORN_GRACEFUL_TIMEOUT", 30)
keepalive: int = _env_int("GUNICORN_KEEPALIVE", 5)
max_requests: int = _env_int("GUNICORN_MAX_REQUESTS", 1000)
max_requests_jitter: int = _env_int("GUNICORN_MAX_REQUESTS_JITTER", 100)

accesslog: str = os.environ.get("GUNICORN_ACCESS_LOG", "-")
errorlog: str = os.environ.get("GUNICORN_ERROR_LOG", "-")
loglevel: str = os.environ.get("GUNICORN_LOG_LEVEL", "info")

# Trust X-Forwarded-* headers only from the reverse proxy. Defaults to all
# addresses so a container behind an unknown proxy still works; set this to the
# proxy CIDR/IPs in environments where the app is directly reachable.
forwarded_allow_ips: str = os.environ.get("GUNICORN_FORWARDED_ALLOW_IPS", "*")
