# AGENTS.md

Django 6.1 server-rendered app on Python 3.15.2, PostgreSQL, and OpenStack
Keystone v3 auth. There is no DRF/API layer, Celery, or frontend build pipeline.

## Setup and commands

- Bootstrap: `make install`, `cp .env.example .env`, `make db-up`, `make migrate`.
- Manual login requires `make fake-keystone` (terminal 1) and `make run`
  (terminal 2). Any username works with password `password`.
- Make targets use `.venv/bin/python`; activating the virtualenv is optional.
- `make test` is the serial, authoritative local run. `make test-fast` is
  `pytest -n auto`; use `-n 2` if PostgreSQL connections or disk are tight.
- Focused test:
  `.venv/bin/python -m pytest accounts/tests/test_backend.py -k <pattern> --no-cov`
  Plain `pytest` enforces the global 92% coverage floor and will fail a partial run.
- All tests need the database running (`make db-up`).
- Before a PR: `make pre-commit`, `make types`, `make test`, `make release-check`.
  CI runs lint, production deployment checks, strict mypy, parallel pytest, and
  `pip-audit`.
- `make release-check` supplies throwaway production settings; do not run
  `check --deploy` against local settings.

## Authentication constraints

- All login goes through `accounts.backends.KeystoneBackend` and
  `accounts.keystone`. Do not add a local password backend, local superuser, or
  `createsuperuser` flow; passwords are never stored.
- `accounts.User.pk` is the Keystone user UUID. Usernames are unique per
  `(domain_id, username)`, not globally; `auth.W004` is intentionally silenced.
- `is_staff` and `is_superuser` are derived at login from
  `KEYSTONE_STAFF_ROLES` and `KEYSTONE_SUPERUSER_ROLES`. `KEYSTONE_ROLE_MAP` is
  a JSON object mapping roles to local groups. The fake Keystone's `admin` role
  alone does not grant `/admin/` access unless those settings include it.
- The Keystone token lives server-side in the Django session.
  `KeystoneSessionMiddleware` revalidates every 300 seconds, ends the session on
  401/404, and deliberately keeps it during a Keystone outage. Preserve that
  fail-open behavior.
- Downstream OpenStack calls must use
  `accounts.openstack.request(request, ...)` so they use the user's token.

## Testing

- pytest uses `config.settings.test`, which imports local settings and reads
  `.env`. Tests never contact real Keystone; mock HTTP with `responses` and the
  helpers in `accounts/tests/support.py`.
- Use `UserFactory` and `GroupFactory` from `accounts/tests/factories.py`.
  `UserFactory` always sets an unusable password.
- `scripts/check_coverage.py` enforces per-package floors: `accounts` 90%,
  `ops` 95%, `pages` 95%. The global floor is 92%.
- Test layout: `accounts/tests/`, `ops/tests.py`, `pages/tests.py`, and
  `config/tests.py`.

## Migrations and deployment

- Read `docs/migrations.md` before schema changes: use a short `lock_timeout`,
  `AddIndexConcurrently` with `atomic = False`, split schema and data
  migrations, and keep `RunPython` transactions short.
- Migrations are a release step (`python manage.py migrate --noinput`) before
  rolling out new containers.
- `collectstatic` is baked into the production image; rebuild the image when
  static assets change rather than running it per release.
- `make seed-demo` is development-only, idempotent, and uses the same UUIDs as
  the fake Keystone server. It refuses production settings.
- Docker Compose runs local settings with `DEBUG=false` against production
  requirements, so debug-toolbar and django-extensions are not available there.
- Production startup fails on an insecure `SECRET_KEY`, a non-HTTPS
  `KEYSTONE_AUTH_URL`, or `KEYSTONE_VERIFY_TLS=false`.

## Dependencies and tooling

- Dependencies are declared in `requirements/*.in` and compiled into hashed
  `.txt` locks. Never hand-edit the locks. Regenerate with:
  `pip-compile --generate-hashes --no-strip-extras --allow-unsafe --output-file=requirements/<name>.txt requirements/<name>.in`
  and commit the `.in` and `.txt` files together.
- Ruff: target Python 3.15, line length 100, double quotes. mypy is strict with
  django-stubs. Migrations are excluded from both.
- The pre-commit mypy hook has its own pinned `additional_dependencies`; keep
  them aligned with `requirements/dev.txt` when adding imports used by settings.
- Settings: `manage.py` uses local, WSGI/ASGI use production, pytest uses test.
  All templates live under the root `templates/` directory; there are no
  app-level template directories.
- Health endpoints: `/healthz` is liveness only; `/readyz` checks the database.
- Deep dives: `docs/auth.md`, `docs/testing.md`, `docs/migrations.md`,
  `docs/deploy.md`, `docs/runbook.md`, and `docs/adr/`. Add an ADR before
  changing the identity path.
