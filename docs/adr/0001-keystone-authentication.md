# 0001. Keystone authentication for application and admin access

- **Status:** Accepted
- **Date:** 2026-12-05
- **Deciders:** tikloud maintainers
- **Related:** [issue #3](https://github.com/tikloud/tikloud/issues/3) (Phase 2 records the decision; implementation lands in Phase 3)

## Context

tikloud is a Django application that manages OpenStack resources. Users already
exist in an OpenStack cloud and authenticate against its identity service,
Keystone. The application needs two kinds of access:

1. **End-user authentication** — a person signs in to tikloud with the same
   credentials they use for the cloud, and the application acts on their behalf
   when calling OpenStack APIs.
2. **Administrative access** — operators sign in to the Django admin and manage
   application data without a second set of credentials.

The current Django project uses a custom `accounts.User` model and local
password authentication. Duplicating cloud identities locally would create two
sources of truth, require password synchronization or resets, and make
offboarding unreliable. It would also encourage storing cloud passwords in the
application database, which is a security liability.

Keystone v3 is the identity API exposed by the target OpenStack deployment. It
supports password, token, and application-credential authentication, project
scoping, roles, and token validation. `keystoneauth1` is the maintained Python
client library for it.

## Options considered

### Option A — Keystone v3 through `keystoneauth1` (chosen)

Authenticate users directly against Keystone with `keystoneauth1`, keep only the
Keystone user UUID and display metadata locally, and use Keystone-scoped tokens
for downstream OpenStack calls.

- **Pros:** one identity source; no local password storage; roles and project
  membership stay authoritative in OpenStack; works for both the web login and
  admin; token validation and scoping are handled by a maintained library.
- **Cons:** login depends on Keystone availability; token expiry and revocation
  must be handled; local development and tests need a fake or recorded Keystone;
  role-to-permission mapping needs an explicit policy.

### Option B — Local Django passwords with periodic synchronization

Keep Django password authentication and mirror Keystone users into the local
database.

- **Pros:** no runtime dependency on Keystone for login; familiar Django admin.
- **Cons:** two credential stores; synchronization lag and drift; password
  resets and offboarding are unreliable; still needs a service account for
  downstream calls; stores cloud passwords locally.

### Option C — OIDC or SAML federation in front of Django

Delegate login to an external identity provider and map claims to Django users.

- **Pros:** standards-based single sign-on; Django stays unaware of Keystone.
- **Cons:** the target cloud exposes Keystone, not a general OIDC/SAML IdP for
  this application; adds a federation component and claim-mapping layer that
  the deployment does not otherwise need; downstream OpenStack calls still
  require Keystone tokens.

### Option D — Custom token exchange endpoint

Exchange a Keystone token for a locally issued session token.

- **Pros:** full control over session lifetime.
- **Cons:** reimplements validation, revocation, and scoping already provided by
  `keystoneauth1`; more security-sensitive code to maintain.

## Decision

We will authenticate application and admin users with **OpenStack Keystone
v3**, using `keystoneauth1` as the only client.

- **End-user login:** collect username, password, and project/domain scope, call
  Keystone to obtain a scoped token, and establish a Django session keyed to the
  Keystone user UUID. The password is used only for that exchange and is never
  persisted.
- **Admin login:** use the same Keystone authentication path. Administrative
  rights are granted by an explicit mapping from Keystone roles or groups to
  Django `is_staff`/`is_superuser`; they are not inferred from a local password.
- **Downstream OpenStack calls:** use the authenticated user's Keystone token and
  project scope, so OpenStack enforces authorization. Service-level operations
  use a dedicated Keystone service account or application credential with the
  minimum required roles.
- **User identity:** the local `accounts.User` record is keyed by the Keystone
  user **UUID**. Usernames and email addresses are display attributes that may
  change; the UUID is the stable identifier.
- **No local passwords:** the application does not store or validate passwords,
  and it does not offer a password login fallback. Local superuser creation is
  not part of the production authentication path.
- **Token handling:** tokens are kept server-side in the session or a cache, are
  never exposed to the browser, and are refreshed or re-authenticated on expiry.
  Revocation and logout invalidate the local session.

This ADR records the decision only. Implementation, including the custom
authentication backend, login flow, role mapping, and test fakes, is Phase 3
work and must follow this record.

## Consequences

- Login and admin access require network reachability to Keystone. The
  readiness probe and error pages must distinguish an identity outage from an
  application failure, and login failures must not leak whether a username
  exists.
- Sessions become dependent on token lifetime. The implementation needs a
  refresh or re-authentication strategy and a clear logout path.
- Tests cannot rely on a live cloud. Phase 3 needs a fake Keystone backend or
  recorded `keystoneauth1` responses, plus factories for Keystone-backed users.
- Role-to-permission mapping is now an explicit security boundary. Changes to
  it need review and tests.
- Local development still needs a way to sign in. A development-only fake
  identity provider is acceptable if it is impossible to enable in production.
- If Keystone is replaced or the application must support multiple clouds, this
  decision should be revisited with a superseding ADR rather than edited in
  place.

## References

- [OpenStack Keystone v3 API](https://docs.openstack.org/api-ref/identity/v3/)
- [`keystoneauth1` documentation](https://docs.openstack.org/keystoneauth/latest/)
- [Django custom authentication backends](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/#writing-an-authentication-backend)
