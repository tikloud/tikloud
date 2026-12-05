# Deployment

The production image runs Gunicorn against `config.wsgi:application` with
`config.settings.production`. WhiteNoise serves static files from the image,
so no separate static host is required.

## Environment variables

Required:

| Variable | Notes |
| --- | --- |
| `SECRET_KEY` | Strong, unique value. Startup fails if it starts with `django-insecure`. |
| `ALLOWED_HOSTS` | Comma-separated hostnames, e.g. `tikloud.example.com`. |
| `DATABASE_URL` | `postgres://user:password@host:5432/database`. |
| `DEFAULT_FROM_EMAIL` | Envelope/from address for application mail. |
| `SERVER_EMAIL` | Address used for error mail (defaults to a local root address). |

Commonly set:

| Variable | Default | Notes |
| --- | --- | --- |
| `CSRF_TRUSTED_ORIGINS` | empty | e.g. `https://tikloud.example.com`. |
| `SECURE_SSL_REDIRECT` | `true` | Set `false` only when TLS terminates upstream and cannot be detected. |
| `CONN_MAX_AGE` | `60` | Database connection reuse. |
| `LOG_LEVEL` | `INFO` | |
| `LOG_FORMAT` | `plain` | `json` for structured logs. |
| `ADMINS` / `MANAGERS` | `[]` | JSON list of `[name, email]` pairs. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | | SMTP delivery. |
| `SENTRY_DSN` | unset | Enables Sentry when set. |
| `SENTRY_ENVIRONMENT` | `production` | Sentry environment tag. |
| `SENTRY_RELEASE` | unset | Usually the git SHA or image tag. |
| `SENTRY_TRACES_SAMPLE_RATE` | `0` | `0` disables performance tracing. |

Gunicorn (all optional):

| Variable | Default |
| --- | --- |
| `GUNICORN_BIND` | `0.0.0.0:8000` |
| `GUNICORN_WORKERS` | `3` |
| `GUNICORN_TIMEOUT` | `60` |
| `GUNICORN_GRACEFUL_TIMEOUT` | `30` |
| `GUNICORN_KEEPALIVE` | `5` |
| `GUNICORN_MAX_REQUESTS` | `1000` |
| `GUNICORN_MAX_REQUESTS_JITTER` | `100` |
| `GUNICORN_ACCESS_LOG` | `-` (stdout) |
| `GUNICORN_ERROR_LOG` | `-` (stderr) |
| `GUNICORN_FORWARDED_ALLOW_IPS` | `*` (restrict to your proxy in production) |

## Build the image

```bash
docker build -t registry.example.com/tikloud:<tag> .
```

The build pins `python:3.15-slim` by index digest and installs
`requirements/production.txt` with a BuildKit pip cache mount. Static files are
collected during the build using throwaway `SECRET_KEY`/`ALLOWED_HOSTS` build
arguments; runtime secrets are not baked in.

BuildKit must be enabled (default with modern Docker). To share the pip cache
between builds:

```bash
docker buildx build --load -t registry.example.com/tikloud:<tag> .
```

## Release step

Run migrations once per release, before rolling out new application
containers:

```bash
docker run --rm \
  --env-file .env \
  registry.example.com/tikloud:<tag> \
  python manage.py migrate --noinput
```

`collectstatic --noinput` is baked into the image, so it is **not** part of the
per-release command. Rebuild and redeploy the image whenever static assets
change.

## Health and readiness probes

| Endpoint | Purpose | Expected |
| --- | --- | --- |
| `GET /healthz` | Liveness. No database access. | `200 {"status": "ok"}` |
| `GET /readyz` | Readiness. Runs `SELECT 1`. | `200 {"status": "ok", "database": "ok"}`; `503` when the database is unreachable |

The image defines a `HEALTHCHECK` that calls `/healthz` with Python's standard
library (no `curl` in the image), using a `Host` header taken from
`ALLOWED_HOSTS` so it works behind any configured hostname. Point your load
balancer or orchestrator's readiness probe at `/readyz` and its liveness probe
at `/healthz`.

Both endpoints are public and unauthenticated by design; do not put sensitive
information in their responses.

## Rollback

1. Scale the failing deployment down but keep one instance for investigation
   if the issue is not data-related.
2. Redeploy the previous image tag. Images are immutable, so rollback is a tag
   change, not a rebuild.
3. If the release included a migration, restore the database from the latest
   backup (see [runbook.md](runbook.md)). Django migrations are not
   automatically reversible and destructive changes must be reversed
   deliberately.
4. Confirm `/healthz` and `/readyz` return `200` before sending traffic.
5. Record the incident and follow up with a postmortem.

Roll forward when possible: additive migrations are usually safe to keep while
running the older application version.

## Media storage

User uploads currently live on the container filesystem at `/app/media`. This
is only suitable for a single instance. Run the container with a persistent
volume mounted at `/app/media`:

```bash
docker run -v tikloud_media:/app/media ...
```

For multiple replicas or ephemeral hosts, move `MEDIA` to S3-compatible object
storage (e.g. `django-storages` with `S3Boto3Storage`) in a later phase. Until
then, back up the media volume alongside database backups.
