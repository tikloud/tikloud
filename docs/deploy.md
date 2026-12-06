# Deployment

The production image runs Gunicorn against `config.wsgi:application` with
`config.settings.production`. WhiteNoise serves static files from the image,
so no separate static host is required.

The landing-page stylesheet is compiled in a dedicated Node.js build stage
(Tailwind CSS 4 + daisyUI 5) before `collectstatic` runs. The generated
`static/css/landing.css` is not committed and the runtime image contains no
Node.js toolchain.

Translation catalogs are compiled in a dedicated gettext build stage. Committed
`.po` files are converted to `.mo` files and copied into the runtime image; the
runtime image contains no gettext toolchain.

## Environment variables

Required:

| Variable | Notes |
| --- | --- |
| `SECRET_KEY` | Strong, unique value. Startup fails if it starts with `django-insecure`. |
| `ALLOWED_HOSTS` | Comma-separated hostnames, e.g. `tikloud.example.com`. |
| `DATABASE_URL` | `postgres://user:password@host:5432/database`. |
| `DEFAULT_FROM_EMAIL` | Envelope/from address for application mail. |
| `SERVER_EMAIL` | Address used for error mail (defaults to a local root address). |
| `KEYSTONE_AUTH_URL` | Keystone v3 endpoint. Must be `https://` or startup fails. TLS verification cannot be disabled. |
| `SITE_URL` | Canonical public origin. Must be `https://` or startup fails. Used for canonical links, Open Graph, sitemap, and robots.txt. |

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
| `KEYSTONE_USER_DOMAIN` | `Default` | Domain used for password authentication. |
| `KEYSTONE_PROJECT` | empty | Project scope for tokens; empty is unscoped. |
| `KEYSTONE_PROJECT_DOMAIN` | user domain | Domain of the project. |
| `KEYSTONE_TIMEOUT` | `10` | Keystone HTTP timeout. |
| `KEYSTONE_CONNECT_RETRIES` | `1` | Connection retries. |
| `KEYSTONE_VERIFY_TLS` | `true` | Must remain `true` in production. |
| `KEYSTONE_INTERFACE` | `public` | Catalog interface for downstream calls. |
| `KEYSTONE_REGION` | empty | Optional region restriction. |
| `KEYSTONE_VALIDATE_INTERVAL` | `300` | Seconds between token revalidations. |
| `KEYSTONE_STAFF_ROLES` | empty | Keystone roles that grant Django admin access. |
| `KEYSTONE_SUPERUSER_ROLES` | empty | Keystone roles that grant superuser access. |
| `KEYSTONE_ROLE_MAP` | `{}` | JSON mapping of Keystone roles to local groups. |
| `AXES_ENABLED` | `true` | Keep enabled: protects app and admin logins. |
| `AXES_FAILURE_LIMIT` | `5` | Failed attempts before lockout. |
| `AXES_COOLOFF_TIME` | `1` | Lockout duration in hours. |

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

## Identity configuration

There is no local password authentication and no local superuser. Before the
first deploy, decide which Keystone roles may administer tikloud:

```dotenv
KEYSTONE_STAFF_ROLES=cloud-admin
KEYSTONE_SUPERUSER_ROLES=cloud-admin
KEYSTONE_ROLE_MAP={"cloud-admin": ["Operators"], "reader": ["ReadOnly"]}
```

Staff/superuser flags are derived from these roles at login and are read-only in
the admin. To revoke access, remove the role in Keystone (and optionally clear
`is_active` in the admin for an immediate block). See [auth.md](auth.md).

The application must be able to reach Keystone from every web and migration
container. A Keystone outage does not crash the app: `/health` and `/readyz`
still report the process and database state, and login shows a distinct
identity-service error. Token revocation on logout is best-effort; an
unreachable Keystone never blocks ending the local session.

`KEYSTONE_AUTH_URL` is required. Production startup fails on a missing URL, a
non-HTTPS URL, or `KEYSTONE_VERIFY_TLS=false`. The image build supplies a
throwaway HTTPS URL for `collectstatic` only.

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
| `GET /health` | Liveness. No database access. | `200 {"status": "ok"}` |
| `GET /readyz` | Readiness. Runs `SELECT 1`. | `200 {"status": "ok", "database": "ok"}`; `503` when the database is unreachable |

The image defines a `HEALTHCHECK` that calls `/health` with Python's standard
library (no `curl` in the image), using a `Host` header taken from
`ALLOWED_HOSTS` and `X-Forwarded-Proto: https` so the HTTPS redirect does not
turn the probe into a `301`. Point your load balancer or orchestrator's
readiness probe at `/readyz` and its liveness probe at `/health`.

`/readyz` deliberately checks only the database. Keystone outages do not make
the application unready to serve pages; login surfaces a distinct identity
service error instead. See [auth.md](auth.md).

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
4. Confirm `/health` and `/readyz` return `200` before sending traffic.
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
