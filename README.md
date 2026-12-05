# tikloud

Django 6.1 web application (server-rendered templates) backed by PostgreSQL.

## Requirements

- Python 3.15
- Docker (for the local PostgreSQL database)

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt

cp .env.example .env
# Set SECRET_KEY in .env to a long random string.

docker compose up -d db
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://localhost:8000/ for the home page and http://localhost:8000/admin/ for the admin.

### Generate a secret key

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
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
| `CSRF_TRUSTED_ORIGINS` | Comma-separated origins, e.g. `https://tikloud.example.com`. |
| `DATABASE_URL` | e.g. `postgres://user:pass@host:5432/db`. |
| `CONN_MAX_AGE` | Database connection reuse in seconds (default 0 local, 60 production). |
| `TIME_ZONE` | Defaults to `UTC`. |
| `LOG_LEVEL` | Defaults to `INFO`. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | SMTP settings used in production. |

## Development commands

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

Tests use the `.env` database settings; make sure `docker compose up -d db` is running first.

Static types are enforced with mypy `strict = true` and `django-stubs` (configured in
`pyproject.toml`). Install the git hooks once with:

```bash
pre-commit install
```

## Dependency management

Dependencies are declared in `requirements/*.in` and compiled with pip-tools
7.7.0 into hashed lock files. Change a pin in the relevant `.in` file, then
regenerate the lock file:

```bash
pip-compile --generate-hashes --no-strip-extras \
  --output-file=requirements/base.txt requirements/base.in
pip-compile --generate-hashes --no-strip-extras --allow-unsafe \
  --output-file=requirements/dev.txt requirements/dev.in
pip-compile --generate-hashes --no-strip-extras \
  --output-file=requirements/production.txt requirements/production.in
```

Commit the `.in` and `.txt` files together. CI installs the hashed locks and
runs `pip-audit` on every pull request and weekly.

## Project layout

```
config/            settings, URLs, WSGI/ASGI entrypoints
accounts/          custom user model (AUTH_USER_MODEL)
pages/             template-rendered pages
templates/         project-level templates
static/            project-level static files
requirements/      pip-tools sources and hashed locks
```

## Docker

Run the full stack (database + Django dev server):

```bash
docker compose up --build
```

Build and run the production image:

```bash
docker build -t tikloud .
docker run --rm -p 8000:8000 --env-file .env \
  -e DJANGO_SETTINGS_MODULE=config.settings.production \
  -e ALLOWED_HOSTS=localhost \
  tikloud
```

Run `python manage.py collectstatic --noinput` during release; WhiteNoise then
serves the hashed assets directly from the app container.
