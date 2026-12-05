# syntax=docker/dockerfile:1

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
