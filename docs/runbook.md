# Runbook

Operational procedures. See [deploy.md](deploy.md) for deployment and
environment configuration.

## Database backup

`scripts/db_backup.sh` writes a timestamped PostgreSQL custom-format dump. It
uses `DATABASE_URL` when set and otherwise falls back to the compose `db`
service.

```bash
# Against a managed database / any host with pg_dump installed:
DATABASE_URL=postgres://user:pass@host:5432/tikloud ./scripts/db_backup.sh

# Against the local compose database:
./scripts/db_backup.sh
```

Dumps are written to `backups/tikloud-<UTC timestamp>.dump` (override with
`BACKUP_DIR`). The script sets `set -euo pipefail` and a restrictive umask.
Copy dumps off the host and verify them regularly; a backup that has never been
restored is not a backup.

A database restore does not restore Keystone identities or sessions. After a
restore, users sign in again through Keystone; any local `is_active` blocks
stored in the restored dump come back with it.

Verify a dump without restoring it:

```bash
pg_restore --list backups/tikloud-20260101T000000Z.dump | head
```

## Database restore

Stop application traffic (or scale the app to zero) before restoring.

1. Create an empty target database if necessary.
2. Restore the dump:

   ```bash
   pg_restore \
     --clean --if-exists \
     --no-owner --no-privileges \
     --dbname="$DATABASE_URL" \
     backups/tikloud-20260101T000000Z.dump
   ```

   For the compose database:

   ```bash
   docker compose exec -T db \
     pg_restore --clean --if-exists --no-owner --no-privileges \
     --username="${POSTGRES_USER:-tikloud}" \
     --dbname="${POSTGRES_DB:-tikloud}" \
     < backups/tikloud-20260101T000000Z.dump
   ```

3. Verify migrations are applied and the application starts:

   ```bash
   python manage.py showmigrations
   curl -fsS http://localhost:8000/readyz
   ```

4. Restore traffic and confirm `/healthz` and `/readyz` return `200`.

`--clean` drops existing objects before recreating them. Restoring over a live
database can destroy data, so confirm the target first.

## Health endpoints

```bash
curl -i http://localhost:8000/healthz   # 200, no database access
curl -i http://localhost:8000/readyz    # 200, or 503 if the database is down
```

## Identity service (Keystone) outage

Authentication depends on Keystone, but the application stays up. Symptoms:

- `/healthz` and `/readyz` return `200` (process and database are fine).
- `POST /accounts/login/` or `/admin/login/` returns the login page with
  "identity service cannot be reached".
- Existing sessions keep working through the outage. The session middleware
  fails open on connection errors and retries revalidation on the next request.

Check reachability from the application container:

```bash
curl -fsS "$KEYSTONE_AUTH_URL"
```

Recovery is automatic once Keystone is reachable. Do not disable TLS
verification or point production at a plain-HTTP fake. If users were signed out
because their tokens expired during the outage, they simply sign in again.

## Login, lockout, and admin access

- Invalid credentials and unknown accounts produce the same generic error by
  design; do not ask users to distinguish them.
- `django-axes` locks a username/IP pair after `AXES_FAILURE_LIMIT` failures for
  `AXES_COOLOFF_TIME` hours. Wait for the cool-off or clear the matching entry
  in the `axes_accessattempt` / `axes_accessfailure` tables. Never disable axes
  in production to work around a lockout.
- Staff and superuser access comes only from `KEYSTONE_STAFF_ROLES` and
  `KEYSTONE_SUPERUSER_ROLES`. A user must sign out and back in after a role
  change. `is_staff` and `is_superuser` cannot be changed in the admin.
- `is_active` in the admin is an emergency block and is never reset by a later
  Keystone login. Clear it only after the identity issue is resolved.
- Token expiry is visible on `/accounts/profile/`. `KEYSTONE_VALIDATE_INTERVAL`
  controls how often tokens are revalidated against Keystone.

## Request IDs

Every response includes `X-Request-ID`. Callers may supply their own value; it
is reused and logged. Use it to correlate a user report with application logs.

When `LOG_FORMAT=json`, each log line is a JSON object containing `request_id`,
`level`, `logger`, `message`, and `time`.

## Sentry

Set `SENTRY_DSN` (plus `SENTRY_ENVIRONMENT` and `SENTRY_RELEASE`) on the
application. Events are sent only from the production settings module; local
development never requires or initialises the SDK.

## Container health

The image's `HEALTHCHECK` calls `/healthz` every 30 seconds. Inspect it with:

```bash
docker inspect --format='{{json .State.Health}}' <container>
```
