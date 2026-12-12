# syntax=docker/dockerfile:1

# Build the landing-page stylesheet (Tailwind CSS 4 + daisyUI 5) in a separate
# stage so the runtime image needs no Node.js toolchain. Pinned by index digest
# so builds are reproducible. Refresh with:
#   docker pull node:26.15.0-alpine
#   docker inspect --format='{{index .RepoDigests 0}}' node:26.15.0-alpine
FROM node:26.15.0-alpine@sha256:86e5f875d14818ce8131f24a3e8936c20694140045b8f03b645e60534852424e AS assets

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY assets ./assets
COPY templates ./templates
RUN mkdir -p static/css && npm run build:css

# Compile gettext catalogs in a separate stage so the runtime image does not
# carry the GNU gettext toolchain. Source .po files are committed; .mo files
# are generated here and in CI.
FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS translations

RUN apt-get update \
    && apt-get install --no-install-recommends -y gettext \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY locale ./locale
RUN find locale -name '*.po' -exec sh -c 'msgfmt -o "${1%.po}.mo" "$1"' _ {} \;

# Pinned by index digest so builds are reproducible. Refresh with:
#   docker pull python:3.15-slim
#   docker inspect --format='{{index .RepoDigests 0}}' python:3.15-slim
FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --create-home app

COPY requirements ./requirements
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip \
    && pip install -r requirements/production.txt

COPY --chown=app:app . .
COPY --from=assets /app/static/css/landing.css ./static/css/landing.css
COPY --from=translations /app/locale ./locale

# Static assets are baked into the image so a fresh container serves hashed
# files without a manual collectstatic step. The credentials below are used
# only while building and are throwaway values, not runtime secrets.
ARG SECRET_KEY=build-only-collectstatic-secret-key-not-used-at-runtime
ARG ALLOWED_HOSTS=localhost
RUN mkdir -p /app/staticfiles /app/media \
    && DJANGO_SETTINGS_MODULE=config.settings.production \
       SECRET_KEY="${SECRET_KEY}" \
       ALLOWED_HOSTS="${ALLOWED_HOSTS}" \
       KEYSTONE_AUTH_URL="https://keystone.invalid/v3" \
       python manage.py collectstatic --noinput \
    && chown -R app:app /app

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "scripts/healthcheck.py"]

CMD ["gunicorn", "-c", "gunicorn.conf.py", "config.wsgi:application"]
