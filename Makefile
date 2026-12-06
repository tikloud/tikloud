PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
NPM ?= npm
LANGUAGES ?= en fr

.PHONY: install assets watch-assets db-up db-down migrate makemigrations messages compilemessages run fake-keystone seed-demo test test-fast coverage lint format types pre-commit audit check release-check

install: ## Install Python and frontend dependencies, then build the stylesheet.
	$(PIP) install -r requirements/dev.txt
	$(NPM) ci
	$(NPM) run build:css

assets: ## Build the landing-page stylesheet (Tailwind CSS + daisyUI).
	$(NPM) run build:css

watch-assets: ## Rebuild the landing-page stylesheet on template changes.
	$(NPM) run watch:css

db-up: ## Start the local PostgreSQL service.
	docker compose up -d db

db-down: ## Stop the local Docker Compose stack.
	docker compose down

migrate: ## Apply database migrations.
	$(PYTHON) manage.py migrate

makemigrations: ## Create new migrations from model changes.
	$(PYTHON) manage.py makemigrations

messages: ## Extract translatable strings (requires GNU gettext).
	$(PYTHON) manage.py makemessages $(addprefix -l ,$(LANGUAGES)) --no-obsolete \
		--ignore=.venv --ignore=node_modules --ignore=staticfiles --ignore=media \
		--ignore=.git --ignore=.agents --ignore=.mypy_cache --ignore=.pytest_cache \
		--ignore=.ruff_cache --ignore=reports --ignore=htmlcov

compilemessages: ## Compile .po files into .mo files (requires GNU gettext).
	$(PYTHON) manage.py compilemessages \
		--ignore=.venv --ignore=node_modules --ignore=staticfiles --ignore=media

run: ## Run the local development server.
	$(PYTHON) manage.py runserver

fake-keystone: ## Run the development-only fake Keystone v3 server (127.0.0.1:5000).
	$(PYTHON) scripts/fake_keystone.py

seed-demo: ## Create deterministic demo users and role groups (development only).
	$(PYTHON) manage.py seed_demo

test: ## Run the test suite serially (authoritative local result).
	$(PYTHON) -m pytest

test-fast: ## Run the test suite in parallel with pytest-xdist.
	$(PYTHON) -m pytest -n auto

coverage: ## Run the test suite and enforce per-app coverage floors.
	@mkdir -p reports
	$(PYTHON) -m pytest --cov-report=json:reports/coverage.json
	$(PYTHON) scripts/check_coverage.py

lint: ## Check code with Ruff.
	$(PYTHON) -m ruff check .

format: ## Format code with Ruff.
	$(PYTHON) -m ruff format .

types: ## Type-check the project with mypy (strict).
	$(PYTHON) -m mypy .

pre-commit: ## Run every pre-commit hook on all files.
	$(PYTHON) -m pre_commit run --all-files

audit: ## Audit installed dependencies for known vulnerabilities.
	$(PYTHON) -m pip_audit --progress-spinner off

check: ## Run Django system checks with local settings.
	$(PYTHON) manage.py check

release-check: ## Run production deployment checks with throwaway settings.
	DJANGO_SETTINGS_MODULE=config.settings.production \
	SECRET_KEY="release-check-only-not-a-real-secret-key-0123456789-abcdefghijklmnopqrstuvwxyz" \
	ALLOWED_HOSTS=example.com \
	SITE_URL="https://example.com" \
	KEYSTONE_AUTH_URL="https://keystone.example.com/v3" \
	$(PYTHON) manage.py check --deploy --fail-level WARNING
