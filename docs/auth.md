# Authentication

tikloud authenticates every user against **OpenStack Keystone v3**. There is no
local password store and no local superuser fallback. The decision and its
trade-offs are recorded in
[ADR 0001](adr/0001-keystone-authentication.md).

## Login flow

1. `POST /accounts/login/` or `POST /admin/login/` collects a username and
   password.
2. `accounts.backends.KeystoneBackend` calls Keystone with
   `keystoneauth1` and the configured user domain/project scope.
3. The password is used only for that request. It is never written to the
   database, the session, or a log line.
4. The returned token and a small identity snapshot are stored in the Django
   session, server-side. The browser only receives the session cookie.
5. The local `accounts.User` row is keyed by the Keystone user **UUID**.
   Username, domain, email, display name, roles, and staff/superuser flags are
   refreshed on every login.

Invalid credentials always produce the same generic form error, whether the
account exists or not. A Keystone outage produces a separate "identity service
unavailable" message because it is an operational problem, not a credential
problem.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `KEYSTONE_AUTH_URL` | empty | Keystone v3 URL, e.g. `https://keystone.example.com/v3`. Required in production and must be `https://`. |
| `KEYSTONE_USER_DOMAIN` | `Default` | Domain used for password authentication and natural-key lookups. |
| `KEYSTONE_PROJECT` | empty | Project (tenant) to scope tokens to. Empty means unscoped. |
| `KEYSTONE_PROJECT_DOMAIN` | user domain | Domain of `KEYSTONE_PROJECT`. |
| `KEYSTONE_TIMEOUT` | `10` | HTTP timeout in seconds. |
| `KEYSTONE_CONNECT_RETRIES` | `1` | Connection retries for Keystone requests. |
| `KEYSTONE_VERIFY_TLS` | `true` | Verify the Keystone TLS certificate. Must stay `true` in production. |
| `KEYSTONE_INTERFACE` | `public` | Catalog interface used for downstream calls. |
| `KEYSTONE_REGION` | empty | Optional region restriction for downstream endpoints. |
| `KEYSTONE_VALIDATE_INTERVAL` | `300` | Seconds between token revalidations. |
| `KEYSTONE_STAFF_ROLES` | empty | Keystone roles that grant Django admin (`is_staff`). |
| `KEYSTONE_SUPERUSER_ROLES` | empty | Keystone roles that grant `is_superuser`. |
| `KEYSTONE_ROLE_MAP` | `{}` | JSON object mapping Keystone roles to local group names. |
| `AXES_ENABLED` | `true` | Enable login lockout. |
| `AXES_FAILURE_LIMIT` | `5` | Failed attempts before lockout. |
| `AXES_COOLOFF_TIME` | `1` | Lockout duration in hours. |

`KEYSTONE_ROLE_MAP` values are lists, so one Keystone role can grant several
local groups:

```dotenv
KEYSTONE_ROLE_MAP={"cloud-admin": ["Operators", "Support"], "reader": ["ReadOnly"]}
```

Unmapped roles are mirrored as a local group with the same name. Keystone is
the source of truth: groups that no longer correspond to a role are removed at
login.

### Admin access

The admin is not a separate login path. Set:

```dotenv
KEYSTONE_STAFF_ROLES=cloud-admin
KEYSTONE_SUPERUSER_ROLES=cloud-admin
```

A user with the `cloud-admin` role can then sign in at `/admin/`. Staff status
without a matching superuser role still allows the admin UI but only the
permissions granted through groups and Django permissions. `is_staff` and
`is_superuser` are read-only in the admin; change the Keystone role assignment
instead. `is_active` is editable for emergency deactivation and is never
reactivated by a later login.

## Session and token lifecycle

`accounts.middleware.KeystoneSessionMiddleware` runs after Django's
authentication middleware:

- If the stored token is expired, it logs the user out and redirects to the
  login page with a safe `next` parameter.
- Every `KEYSTONE_VALIDATE_INTERVAL` seconds it calls
  `GET /v3/auth/tokens` to confirm the token was not revoked.
- A 401/404 from Keystone ends the session.
- A network error or 5xx keeps the session and logs a warning (availability
  over strictness). The next request retries.

`POST /accounts/logout/` revokes the token at Keystone when possible, then
flushes the local session. Logout is POST-only and CSRF-protected.

## Downstream OpenStack calls

Use `accounts.openstack` with the request object:

```python
from accounts import openstack

servers = openstack.request(request, "GET", "compute", "/servers").json()
```

The helper builds a `keystoneauth1` session from the user's stored token and
resolves the endpoint from the token catalog. OpenStack evaluates authorization
for that user and project; tikloud never uses a shared password. An expired or
revoked token means re-login, not silent re-authentication.

`get_service_session(request)` returns the raw session, and
`get_endpoint(request, service_type, interface=..., region=...)` resolves a
catalog endpoint without making a request.

## Local development

`make fake-keystone` runs a development-only stdlib HTTP server on
`http://127.0.0.1:5000/v3` implementing `POST`, `GET`, and `DELETE` on
`/v3/auth/tokens`. Sign in with any username and password `password`; usernames
`admin` and `cloud-admin` get the `admin` role.

```bash
make fake-keystone          # terminal 1
make seed-demo              # optional: deterministic demo rows and role groups
make run                    # terminal 2
```

`make seed-demo` uses the same deterministic UUIDs as the fake server, so the
first login through fake Keystone refreshes the seeded rows instead of creating
duplicate users. It is a development convenience and refuses to run with
production settings.

This fake cannot be enabled in production: the production settings require an
`https://` Keystone URL with TLS verification, and the fake has no TLS. Use a
real Keystone endpoint and service account for staging and production.

## Deferred

Self-service password change, multi-factor authentication, project switching,
and federation are not implemented. Users change passwords through the
OpenStack cloud's own tooling. Add a new ADR before introducing another
identity path.
