# Ti Kloud

Django 6.1 web application (server-rendered templates) backed by PostgreSQL.
The public marketing site lives in the `pages` app and describes Ti Kloud, an
open-source platform as a service for deploying web applications from Git.

## Requirements

- Python 3.15.2 (see `.python-version`)
- Node.js 22+ and npm (for the landing-page Tailwind/daisyUI build)
- Docker (for the local PostgreSQL database)
- GNU make

## Local setup

```bash
python3 -m venv .venv

make install          # pip deps + npm deps + landing stylesheet
cp .env.example .env  # then set SECRET_KEY in .env

make db-up            # docker compose up -d db
make migrate
make seed-demo        # deterministic demo users and role groups (optional)
make fake-keystone    # terminal 1: development-only Keystone on :5000
make run              # terminal 2
```

Open http://localhost:8000/ for the landing page and http://localhost:8000/admin/
for the admin. Sign in with any username and password `password`; `admin` or
`cloud-admin` receives the `admin` role. There is no local superuser and no
`createsuperuser` step: every login is validated by Keystone. See
[docs/auth.md](docs/auth.md) for a real Keystone deployment and the role
mapping.

`make` uses `.venv/bin/python`, `.venv/bin/pip`, and `npm` directly, so
activating the virtualenv is optional. The landing page lives in
`templates/pages/home.html` and is styled with Tailwind CSS 4 + daisyUI 5; after
changing templates or classes run `make assets`, or keep `make watch-assets`
running. `static/css/landing.css` is generated and not committed. See
[docs/setup.md](docs/setup.md) for every Make target, the developer tooling,
parallel tests, and troubleshooting.

### Localization

English is the source language and French is the first translated locale. The
UI is fully wrapped for translation, and the language switcher appears because
`LANGUAGES` contains more than one entry. Catalogs live in `locale/`; `.po`
files are committed and `.mo` files are compiled in CI and the Docker build.
See [docs/i18n.md](docs/i18n.md) for adding a language and the gettext workflow.

### Generate a secret key

```bash
.venv/bin/python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Configuration

Settings live in `config/settings/` and are selected with `DJANGO_SETTINGS_MODULE`:

| Module                     | Used by                          |
| -------------------------- | -------------------------------- |
| `config.settings.local`    | `manage.py`, local development   |
| `config.settings.production` | `config/wsgi.py`, `config/asgi.py`, Docker |
| `config.settings.test`     | pytest                           |

Environment variables are read from `.env` (see `.env.example`):

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Required in production; startup fails on the insecure default. |
| `DEBUG` | Defaults to `true` locally, forced off in production. |
| `ALLOWED_HOSTS` | Comma-separated hostnames. Required in production. |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated origins, e.g. `https://tikloud.org`. |
| `SITE_URL` | Canonical public origin, e.g. `https://tikloud.org`. Used for canonicals, Open Graph, sitemap, and robots.txt. Production requires `https://`. |
| `DATABASE_URL` | e.g. `postgres://user:pass@host:5432/db`. |
| `CONN_MAX_AGE` | Database connection reuse in seconds (default 0 local, 60 production). |
| `TIME_ZONE` | Defaults to `UTC`. |
| `KEYSTONE_AUTH_URL` | Keystone v3 URL, e.g. `https://keystone.example.com/v3`. Required and HTTPS-only in production. |
| `KEYSTONE_USER_DOMAIN` | User domain (default `Default`). |
| `KEYSTONE_PROJECT`, `KEYSTONE_PROJECT_DOMAIN` | Optional project scope for tokens. |
| `KEYSTONE_TIMEOUT`, `KEYSTONE_CONNECT_RETRIES`, `KEYSTONE_VERIFY_TLS` | Transport settings; TLS verification is mandatory in production. |
| `KEYSTONE_INTERFACE`, `KEYSTONE_REGION` | Catalog interface and optional region for downstream OpenStack calls. |
| `KEYSTONE_VALIDATE_INTERVAL` | Seconds between token revalidations (default `300`). |
| `KEYSTONE_STAFF_ROLES`, `KEYSTONE_SUPERUSER_ROLES` | Keystone roles that grant Django admin/superuser access. |
| `KEYSTONE_ROLE_MAP` | JSON object mapping Keystone roles to local groups. |
| `AXES_ENABLED`, `AXES_FAILURE_LIMIT`, `AXES_COOLOFF_TIME` | Login lockout; defaults `true`, `5`, `1` hour. |
| `LOG_LEVEL` | Defaults to `INFO`. |
| `LOG_FORMAT` | `plain` (default) or `json` for structured logs. |
| `DEFAULT_FROM_EMAIL` | From address for application email. |
| `SERVER_EMAIL` | From address for error mail. |
| `ADMINS`, `MANAGERS` | JSON list of `[name, email]` pairs for alerts. |
| `SENTRY_DSN` | Optional; enables Sentry error reporting in production. |
| `SENTRY_ENVIRONMENT`, `SENTRY_RELEASE`, `SENTRY_TRACES_SAMPLE_RATE` | Sentry tags and tracing (default `production`, unset, `0`). |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | SMTP settings used in production. |
| `GUNICORN_*` | Bind, workers, timeouts, request recycling, and logs; see `gunicorn.conf.py`. |

## Authentication

All application and Django admin authentication goes through OpenStack Keystone
v3 using `keystoneauth1`. Local passwords, password validators, and local
superusers are intentionally absent. The local user row is keyed by the Keystone
user UUID, roles are refreshed at every login, and staff/superuser access comes
only from `KEYSTONE_STAFF_ROLES` / `KEYSTONE_SUPERUSER_ROLES`.

Tokens are stored server-side in the Django session and used for downstream
OpenStack calls. Expired or revoked tokens end the session; a Keystone outage is
reported as a service-unavailable login error. `django-axes` locks out repeated
failed attempts for both the application and admin login forms.

See [docs/auth.md](docs/auth.md) for the login flow, role mapping, session
lifecycle, downstream calls, and the development-only fake Keystone.

## Health endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Liveness; always `200` without touching the database. |
| `GET /readyz` | Readiness; runs `SELECT 1` and returns `503` JSON if the database is unreachable. |

Both are public and unauthenticated. The Docker image uses `/health` for its
`HEALTHCHECK`.

## Logging

The default formatter is human-readable. Set `LOG_FORMAT=json` for one JSON
object per line, suitable for log aggregation. Every request gets an
`X-Request-ID` (reused from the caller when provided, generated otherwise),
which is returned in the response header and included in log records by the
request-ID filter. `django.security` is logged at WARNING; `keystoneauth1` and
`urllib3` are quietened to WARNING.

## Email and error reporting

`DEFAULT_FROM_EMAIL` and `SERVER_EMAIL` are read from the environment.
`ADMINS`/`MANAGERS` use JSON, e.g. `ADMINS=[["Ops", "ops@example.com"]]`.
Sentry is opt-in: production initialises the SDK only when `SENTRY_DSN` is set,
with personally identifiable data collection disabled (`data_collection` in
sentry-sdk 3.x) and tracing defaulting to 0. Local development never requires
it.

Error pages for `403`, `404`, and `500` live in `templates/` and are wired
through custom handlers in `config/urls.py`.


## Development commands

`make` wraps the common commands with the project virtualenv:

```bash
make migrate          # apply database migrations
make makemigrations   # create migrations from model changes
make seed-demo        # deterministic demo users and role groups (development only)
make fake-keystone    # development-only Keystone v3 server on :5000
make test             # pytest + coverage, serial (authoritative local result)
make test-fast        # pytest -n auto (pytest-xdist)
make coverage         # pytest + JSON report + per-app coverage floors
make lint             # ruff check .
make format           # ruff format .
make types            # mypy . (strict)
make audit            # pip-audit
make pre-commit       # pre-commit run --all-files
make check            # Django system checks with local settings
make release-check    # production check --deploy
```

The underlying commands are still available:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py test            # Django test runner
pytest                           # pytest + coverage (requires the db service)
ruff check .                     # lint
ruff format .                    # format
mypy .                           # strict type checking
pip-audit                        # audit installed dependencies
pre-commit run --all-files       # run every hook
python manage.py check --deploy --settings=config.settings.production
```

Tests use the `.env` database settings; run `make db-up` first.

CI runs `pytest -n auto` (pytest-xdist) with JUnit, XML, JSON, and HTML reports,
then enforces per-app coverage floors with `scripts/check_coverage.py`. The
serial `make test` target remains the authoritative local loop for debugging
ordering-sensitive behaviour. `make coverage` writes
`reports/coverage.json` and checks the `accounts` (90%), `ops` (95%), and
`pages` (95%) line floors. `factory_boy` factories live in
`accounts/tests/factories.py`, and `make seed-demo` creates deterministic demo
users and role groups for the fake Keystone server. See
[docs/testing.md](docs/testing.md) for details.

pytest-xdist workers each create their own test database, so the parallel run
needs more connections and disk than the serial one. Use `pytest -n 2` to bound
the worker count. Tests that share external state or depend on ordering should
stay serial.

Local settings add django-debug-toolbar and django-extensions only when
`DEBUG` is true. Neither is installed in production or in the production image.

Static types are enforced with mypy `strict = true` and `django-stubs` (configured in
`pyproject.toml`). Install the Git hooks once with:

```bash
pre-commit install
```

## Dependency management

Dependencies are declared in `requirements/*.in` and compiled with pip-tools
7.7.0 into hashed lock files. Change a pin in the relevant `.in` file, then
regenerate the lock file:

```bash
pip-compile --generate-hashes --no-strip-extras --allow-unsafe \
  --output-file=requirements/base.txt requirements/base.in
pip-compile --generate-hashes --no-strip-extras --allow-unsafe \
  --output-file=requirements/dev.txt requirements/dev.in
pip-compile --generate-hashes --no-strip-extras --allow-unsafe \
  --output-file=requirements/production.txt requirements/production.in
```

`keystoneauth1` depends on `pbr`, which requires `setuptools` at install time.
`--allow-unsafe` pins those build-time packages so `pip install
--require-hashes` works in a clean environment and in the production image.

Commit the `.in` and `.txt` files together. CI installs the hashed locks and
runs `pip-audit` on every pull request and weekly.

## Project layout

```
config/            settings, URLs, WSGI/ASGI entrypoints, middleware, logging
accounts/          Keystone auth backend, user model, views, session middleware
ops/               /health and /readyz probes
pages/             marketing pages, waitlist, sitemap, and robots.txt
templates/         project-level templates, including 403/404/500 pages
static/            project-level static files
requirements/      pip-tools sources and hashed locks
docs/              setup, deployment, runbook, migration safety, and ADRs
scripts/           operational scripts (database backup)
Makefile           common development commands
.editorconfig      shared editor defaults
.python-version    pinned Python version (3.15.2)
.vscode/           shared editor settings and recommended extensions
gunicorn.conf.py   env-driven Gunicorn configuration
```

## Documentation

- [docs/setup.md](docs/setup.md) — prerequisites, Make targets, environment
  setup, debug toolbar, parallel tests, and common issues.
- [docs/testing.md](docs/testing.md) — factories, demo seed data, serial vs
  parallel runs, and per-package coverage floors.
- [docs/deploy.md](docs/deploy.md) — environment variables, image build, release
  steps, probes, rollback, and the local-media-volume decision.
- [docs/auth.md](docs/auth.md) — Keystone login, role mapping, token lifecycle,
  admin access, downstream calls, and local development.
- [docs/runbook.md](docs/runbook.md) — database backup and restore, health
  checks, identity outages, request IDs, Sentry, and container health.
- [docs/migrations.md](docs/migrations.md) — `lock_timeout`,
  `AddIndexConcurrently`, schema/data separation, and short `RunPython`
  transactions.
- [docs/adr/](docs/adr/README.md) — architecture decision records, including the
  [Keystone authentication decision](docs/adr/0001-keystone-authentication.md).

## Docker

Run the full stack (database + Django dev server):

```bash
make fake-keystone   # terminal 1: Keystone on the host
docker compose up --build
```

The compose web service reaches the host fake Keystone through
`host.docker.internal`. For a real cloud, override `KEYSTONE_AUTH_URL` (and the
role mappings) in the compose environment.

Build and run the production image:

```bash
docker build -t tikloud .
docker run --rm -p 8000:8000 --env-file .env \
  -e DJANGO_SETTINGS_MODULE=config.settings.production \
  -e ALLOWED_HOSTS=localhost,127.0.0.1 \
  -e KEYSTONE_AUTH_URL=https://keystone.example.com/v3 \
  tikloud
```

The production settings refuse to start without an `https://`
`KEYSTONE_AUTH_URL` and with `KEYSTONE_VERIFY_TLS=false`.

The image is based on a digest-pinned `python:3.15-slim`, installs the hashed
production lock with a BuildKit pip cache mount, and bakes
`collectstatic --noinput` into the build so a fresh container serves hashed
static assets immediately. It runs Gunicorn with `gunicorn.conf.py`.

Apply migrations as a release step before rolling out a new image:

```bash
docker run --rm --env-file .env tikloud python manage.py migrate --noinput
```

Rebuild the image when static assets change; static collection is not a
per-release step. See [docs/deploy.md](docs/deploy.md) for the full procedure.
