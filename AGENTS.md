# AGENTS.md

Django 6.1 server-rendered app on Python 3.15.2, PostgreSQL, and OpenStack
Keystone v3 auth. There is no DRF/API layer or Celery. The landing page uses a
Tailwind CSS 4 + daisyUI 5 build compiled into `static/css/landing.css`.

## Setup and commands

- Bootstrap: `make install`, `cp .env.example .env`, `make db-up`, `make migrate`.
  `make install` needs Node 22+ and also runs `npm ci` plus the stylesheet build.
- Manual login requires `make fake-keystone` (terminal 1) and `make run`
  (terminal 2). Any username works with password `password`.
- Make targets use `.venv/bin/python` and `npm`; activating the virtualenv is
  optional.
- After changing landing templates or classes run `make assets` (or
  `make watch-assets` while iterating). `static/css/landing.css` is generated
  and gitignored.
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

## Internationalization

- English is the source language and French is the first translated locale in
  `LANGUAGES`.
  User-facing pages use `i18n_patterns` with `prefix_default_language=False`;
  `/admin/`, `/health`, `/readyz`, and `/i18n/setlang/` stay unprefixed.
- Wrap every user-facing string: `gettext`/`gettext_lazy` in Python and
  `{% translate %}`/`{% blocktranslate trimmed %}` in templates. Do not
  translate brand names, commands, code, URLs, or email addresses.
- `.po` files under `locale/` are committed; `.mo` files are generated. Run
  `make messages` after changing copy and `make compilemessages` after editing a
  catalog. CI and the Docker build compile catalogs with GNU gettext.
- Keep authentication redirect settings as lazy URL reversals so they follow
  the active language.

## Migrations and deployment

- Read `docs/migrations.md` before schema changes: use a short `lock_timeout`,
  `AddIndexConcurrently` with `atomic = False`, split schema and data
  migrations, and keep `RunPython` transactions short.
- Migrations are a release step (`python manage.py migrate --noinput`) before
  rolling out new containers.
- `collectstatic` is baked into the production image; the Docker build compiles
  the landing stylesheet in a Node stage before collecting static files. Rebuild
  the image when static assets change rather than running `collectstatic` per
  release.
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
- Frontend dependencies are declared in `package.json` and pinned in
  `package-lock.json`. Commit both; regenerate with `npm install` (exact
  versions) rather than editing the lock by hand.
- The app shell is `templates/base.html` (Tailwind/daisyUI). Every template
  extends it except the Django admin. The Light/Dark/System choice lives in
  `localStorage` (`tikloud-theme`) and drives `data-theme` on `<html>`; System
  removes the attribute so daisyUI follows `prefers-color-scheme`. Django admin
  keeps its own theme.
- Ruff: target Python 3.15, line length 100, double quotes. mypy is strict with
  django-stubs. Migrations are excluded from both.
- The pre-commit mypy hook has its own pinned `additional_dependencies`; keep
  them aligned with `requirements/dev.txt` when adding imports used by settings.
- Settings: `manage.py` uses local, WSGI/ASGI use production, pytest uses test.
  All templates live under the root `templates/` directory; there are no
  app-level template directories.
- Health endpoints: `/health` is liveness only; `/readyz` checks the database.
- Deep dives: `docs/auth.md`, `docs/testing.md`, `docs/migrations.md`,
  `docs/deploy.md`, `docs/runbook.md`, and `docs/adr/`. Add an ADR before
  changing the identity path.
