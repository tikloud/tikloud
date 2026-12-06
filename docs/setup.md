# Local setup

Everything needed to run, test, and check tikloud on a workstation.

## Prerequisites

- **Python 3.15.2** — pinned in `.python-version`. `pyenv install` and
  `pyenv local` (or any version manager that reads `.python-version`) will pick
  it up.
- **Node.js 22+ and npm** — builds the landing-page stylesheet with Tailwind CSS
  and daisyUI.
- **Docker** with the Compose plugin, for the local PostgreSQL service.
- **GNU make** — preinstalled on macOS and Linux.
- **GNU gettext** — needed only for `make messages` and `make compilemessages`.
  Install it with `brew install gettext` on macOS or
  `sudo apt-get install gettext` on Debian/Ubuntu.
- **Git**, with `gh` only if you need to interact with pull requests.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate

make install          # pip deps + npm deps + landing stylesheet
cp .env.example .env  # then set SECRET_KEY
make db-up            # docker compose up -d db
make migrate
make seed-demo        # optional: deterministic demo users and role groups
make fake-keystone    # terminal 1: development-only Keystone on :5000
make run              # terminal 2
```

Open <http://localhost:8000/> for the home page and
<http://localhost:8000/admin/> for the admin. Sign in with any username and the
password `password`; `admin` and `cloud-admin` receive the `admin` role. There
is no local password database and no `createsuperuser` step.

The Makefile uses `.venv/bin/python` and `.venv/bin/pip` by default, so the
targets work whether or not the virtualenv is activated. Override the
interpreter or installer when needed:

```bash
make test PYTHON=/path/to/python
make install PIP=pip
```

## Make targets

| Target | Runs |
| --- | --- |
| `make install` | `pip install -r requirements/dev.txt`, `npm ci`, and the stylesheet build |
| `make assets` | `npm run build:css` (Tailwind CSS + daisyUI) |
| `make watch-assets` | `npm run watch:css` for live stylesheet rebuilds |
| `make db-up` | `docker compose up -d db` |
| `make db-down` | `docker compose down` |
| `make migrate` | `python manage.py migrate` |
| `make makemigrations` | `python manage.py makemigrations` |
| `make messages` | extract translatable strings into `locale/*/LC_MESSAGES/django.po` |
| `make compilemessages` | compile `.po` catalogs into `.mo` files (requires GNU gettext) |
| `make run` | `python manage.py runserver` |
| `make fake-keystone` | development-only fake Keystone v3 server on `127.0.0.1:5000` |
| `make seed-demo` | deterministic demo users and role groups (development only) |
| `make test` | `pytest` (serial, authoritative local result) |
| `make test-fast` | `pytest -n auto` (parallel, see caveat below) |
| `make coverage` | `pytest` + JSON coverage report + per-app floor checks |
| `make lint` | `ruff check .` |
| `make format` | `ruff format .` |
| `make types` | `mypy .` (strict) |
| `make pre-commit` | `pre-commit run --all-files` |
| `make audit` | `pip-audit` |
| `make check` | `python manage.py check` with local settings |
| `make release-check` | production `check --deploy --fail-level WARNING` with throwaway settings |

## Frontend assets

All application pages use the shared Tailwind/daisyUI shell in
`templates/base.html`; the marketing content lives in `templates/pages/home.html`.
The source lives in `assets/css/landing.css`; the compiled runtime file is
`static/css/landing.css`, which is generated and gitignored. WhiteNoise adds
content hashes when `collectstatic` runs.

### Theming

The nav menu offers **Light**, **Dark**, and **System** (the default). System
follows `prefers-color-scheme`; an explicit choice is stored in `localStorage`
under `tikloud-theme` and applied through `data-theme` on `<html>`. To reset a
browser to following its OS, clear that key:

```js
localStorage.removeItem("tikloud-theme");
```

`templates/base.html` applies the stored choice before the stylesheet loads, so
there is no flash of the wrong theme. Django admin uses Django's own theme and is
not changed by this menu.

### Localization

English is the source language and French is the first translated locale. All user-facing
strings are marked for translation, and the language switcher appears
automatically once a second language is added to `LANGUAGES`. Catalogs live in
`locale/`; `.po` files are committed and `.mo` files are generated.

```bash
make messages                      # extract strings for the configured languages
make messages LANGUAGES="en zh-hans"
make compilemessages               # compile .po files after translating
```

The Docker image and CI compile catalogs with GNU gettext; the runtime image
contains no gettext toolchain. See [i18n.md](i18n.md) for the full workflow.

```bash
make assets         # one-off production-style build
make watch-assets   # rebuild on changes while editing templates
```

Tailwind scans `templates/` directly, so new utility classes are picked up on the
next build. The Docker image and the CI `Frontend assets` job run the same build;
the runtime image never needs Node.js.

Run `make release-check` before opening a pull request. It uses a placeholder
`SECRET_KEY` and `ALLOWED_HOSTS=example.com`, so it does not require production
secrets; any other settings come from `.env` and the production defaults.

Install the Git hooks once so every commit runs the same checks:

```bash
pre-commit install
```

## Environment

Settings live in `config/settings/` and are selected with
`DJANGO_SETTINGS_MODULE`. `manage.py` defaults to `config.settings.local`.

Copy `.env.example` to `.env` and set at least `SECRET_KEY`. The defaults are
sufficient for local development and match `docker-compose.yml`, including
`KEYSTONE_AUTH_URL=http://127.0.0.1:5000/v3` for `make fake-keystone`. To use a
real cloud, point `KEYSTONE_AUTH_URL` at its Keystone v3 endpoint and set
`KEYSTONE_USER_DOMAIN`, `KEYSTONE_PROJECT`, and the role mappings described in
[auth.md](auth.md).

`django-axes` is enabled by default and locks a username/IP pair after five
failed attempts for one hour. Set `AXES_ENABLED=false` only while debugging
locally; never disable it in production. There is no local superuser: grant the
configured staff/superuser role in Keystone instead.

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Do not commit `.env`; it is ignored by Git and Docker.

## Developer tooling

Local settings install developer-only apps when `DEBUG` is true:

- **django-debug-toolbar 8.0.0** — request/SQL/template panels for requests from
  `127.0.0.1`. It is added at the top of `MIDDLEWARE`, so it wraps every other
  middleware. Set `DEBUG=false` to disable it. The Profiling panel is omitted
  because 8.0.0 calls `cProfile.label()`, which Python 3.15 removed; see
  [Common issues](#common-issues).
- **django-extensions 4.1** — extra `manage.py` commands such as `shell_plus`,
  `show_urls`, and `runserver_plus`.

Neither app is in `requirements/production.txt`, `config/settings/production.py`,
or the production Docker image. The pre-commit mypy hook installs them as
`additional_dependencies` because the isolated hook loads
`config.settings.test`, which imports `config.settings.local`.

## Parallel tests

CI runs `pytest -n auto` with pytest-xdist and uploads JUnit, XML, JSON, and HTML
reports. `make test-fast` runs the same parallel command for a fast local loop.
`make test` (serial) remains the authoritative local result when debugging
ordering-sensitive behaviour. `make coverage` runs pytest, writes
`reports/coverage.json`, and enforces the per-package floors.

> **Caveat:** pytest-xdist starts one worker per CPU and each worker creates its
> own PostgreSQL test database (`test_<name>_gw0`, `test_<name>_gw1`, ...). The
> databases are dropped at the end of the run, but parallel runs need more
> connections and disk than serial ones. Tests that share external state, rely
> on execution order, or use transactions across processes must stay serial.
> Use `pytest -n 2` to bound the worker count.

See [testing.md](testing.md) for factories, demo seed data, and the per-app
coverage floors.

## Common issues

**`connection refused` or `database "tikloud" does not exist`**
The database container is not running. Start it with `make db-up` and wait for
the health check, then `make migrate`.

**`ModuleNotFoundError: No module named 'django'`**
A target is using a system Python without the project dependencies. Install the
virtualenv (`.venv`) or pass `PYTHON=.venv/bin/python`.

**`setuptools` is not pinned when installing a lock file**
`keystoneauth1` pulls in `pbr`, which needs `setuptools` at install time.
Regenerate base and production locks with `--allow-unsafe` as shown in the
README; the committed locks already include the build-time pins.

**`psycopg` build errors**
The lock uses `psycopg[binary]`, which ships wheels. Reinstall after upgrading
Python: `make install`. Avoid installing a source-only psycopg into a different
interpreter.

**Port 8000 or 5432 already in use**
Stop the conflicting process, or run `python manage.py runserver 8001` and set
`DATABASE_URL` to the port PostgreSQL is actually listening on. `make db-down`
stops the Compose stack.

**`AttributeError: module 'cProfile' has no attribute 'label'` at `/`**
django-debug-toolbar 8.0.0's Profiling panel is not compatible with Python 3.15.
Local settings omit the panel, so this normally only happens if you restore it.
Clear the stale `djdtProfilingPanel` cookie (or every `djdt*` cookie) for
`localhost:8000`, or enable Profiling again only after upgrading to a
debug-toolbar release that includes the Python 3.15 fix.

**mypy reports missing `debug_toolbar` or `django_extensions`**
The local virtualenv is stale. Run `make install`. If the failure comes from the
pre-commit hook, the hook's `additional_dependencies` in
`.pre-commit-config.yaml` must list the same versions as `requirements/dev.txt`.

**Ruff or mypy cache looks wrong after switching branches**
Delete `.ruff_cache/` or `.mypy_cache/`; both are ignored by Git.

**`check --deploy` warnings locally**
Deployment checks are meant for production settings. Use `make release-check`,
which supplies production settings, an HTTPS `KEYSTONE_AUTH_URL`, and throwaway
values.

**Login fails with "identity service cannot be reached"**
No Keystone is listening at `KEYSTONE_AUTH_URL`. Start `make fake-keystone` for
local work, or point the variable at the real Keystone endpoint. The message is
deliberately different from invalid credentials.

**Login succeeds but `/admin/` denies access**
`is_staff` comes only from `KEYSTONE_STAFF_ROLES`. Add the role assigned in
Keystone to that list, sign out, and sign in again so the role mapping is
refreshed.

**Locked out after repeated failed logins**
Wait for `AXES_COOLOFF_TIME` hours or clear the axes attempts for the
username/IP pair. Do not disable axes in production.
