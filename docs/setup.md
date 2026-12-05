# Local setup

Everything needed to run, test, and check tikloud on a workstation.

## Prerequisites

- **Python 3.15.2** — pinned in `.python-version`. `pyenv install` and
  `pyenv local` (or any version manager that reads `.python-version`) will pick
  it up.
- **Docker** with the Compose plugin, for the local PostgreSQL service.
- **GNU make** — preinstalled on macOS and Linux.
- **Git**, with `gh` only if you need to interact with pull requests.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate

make install          # pip install -r requirements/dev.txt
cp .env.example .env  # then set SECRET_KEY
make db-up            # docker compose up -d db
make migrate
make run
```

Open <http://localhost:8000/> for the home page and
<http://localhost:8000/admin/> for the admin.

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
| `make install` | `pip install -r requirements/dev.txt` |
| `make db-up` | `docker compose up -d db` |
| `make db-down` | `docker compose down` |
| `make migrate` | `python manage.py migrate` |
| `make makemigrations` | `python manage.py makemigrations` |
| `make run` | `python manage.py runserver` |
| `make test` | `pytest` (serial, matches CI) |
| `make test-fast` | `pytest -n auto` (parallel, see caveat below) |
| `make lint` | `ruff check .` |
| `make format` | `ruff format .` |
| `make types` | `mypy .` (strict) |
| `make pre-commit` | `pre-commit run --all-files` |
| `make audit` | `pip-audit` |
| `make check` | `python manage.py check` with local settings |
| `make release-check` | production `check --deploy --fail-level WARNING` with throwaway settings |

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
sufficient for local development and match `docker-compose.yml`. Generate a
secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Do not commit `.env`; it is ignored by Git and Docker.

## Developer tooling

Local settings install developer-only apps when `DEBUG` is true:

- **django-debug-toolbar 8.0.0** — request/SQL/template panels for requests from
  `127.0.0.1`. It is added at the top of `MIDDLEWARE`, so it wraps every other
  middleware. Set `DEBUG=false` to disable it.
- **django-extensions 4.1** — extra `manage.py` commands such as `shell_plus`,
  `show_urls`, and `runserver_plus`.

Neither app is in `requirements/production.txt`, `config/settings/production.py`,
or the production Docker image. The pre-commit mypy hook installs them as
`additional_dependencies` because the isolated hook loads
`config.settings.test`, which imports `config.settings.local`.

## Parallel tests

`make test-fast` runs `pytest -n auto` with pytest-xdist. It is intended for a
fast local loop, not for the required CI job.

> **Caveat:** pytest-xdist starts one worker per CPU and each worker creates its
> own PostgreSQL test database (`test_<name>_gw0`, `test_<name>_gw1`, ...). The
> databases are dropped at the end of the run, but parallel runs need more
> connections and disk than serial ones. Tests that share external state, rely
> on execution order, or use transactions across processes must stay serial.
> Use `pytest -n 2` to bound the worker count, and `make test` for the
> authoritative result.

## Common issues

**`connection refused` or `database "tikloud" does not exist`**
The database container is not running. Start it with `make db-up` and wait for
the health check, then `make migrate`.

**`ModuleNotFoundError: No module named 'django'`**
A target is using a system Python without the project dependencies. Install the
virtualenv (`.venv`) or pass `PYTHON=.venv/bin/python`.

**`psycopg` build errors**
The lock uses `psycopg[binary]`, which ships wheels. Reinstall after upgrading
Python: `make install`. Avoid installing a source-only psycopg into a different
interpreter.

**Port 8000 or 5432 already in use**
Stop the conflicting process, or run `python manage.py runserver 8001` and set
`DATABASE_URL` to the port PostgreSQL is actually listening on. `make db-down`
stops the Compose stack.

**mypy reports missing `debug_toolbar` or `django_extensions`**
The local virtualenv is stale. Run `make install`. If the failure comes from the
pre-commit hook, the hook's `additional_dependencies` in
`.pre-commit-config.yaml` must list the same versions as `requirements/dev.txt`.

**Ruff or mypy cache looks wrong after switching branches**
Delete `.ruff_cache/` or `.mypy_cache/`; both are ignored by Git.

**`check --deploy` warnings locally**
Deployment checks are meant for production settings. Use `make release-check`,
which supplies production settings and throwaway values.
