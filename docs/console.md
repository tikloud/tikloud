# Console

**Repository:** <https://github.com/tikloud/console>  
**Status:** design documentation only — no application code yet

The console is a planned Horizon-style web interface for OpenStack, built on a
Rust stack from the Tokio ecosystem:

- **Tokio** — async runtime, background synchronization and graceful shutdown
- **Axum** — HTTP server foundation, JSON API, health checks and Tower middleware
- **Topcoat** — server-rendered reactive HTML UI, routing and assets (early-stage; pinned)
- **Toasty** — persistence for sessions, encrypted secrets, inventory cache, jobs, preferences and audit
- existing `tikloud/openstack-*` clients — typed OpenStack access

It is a client of existing OpenStack APIs, not a replacement control plane. The
first planned slice covers Keystone, Nova, Glance, Neutron and Cinder, with
Placement consumed indirectly.

## Canonical documentation

Console design belongs to the console repository and is not duplicated here:

- [Console README](https://github.com/tikloud/console/blob/main/README.md)
- [Product scope](https://github.com/tikloud/console/blob/main/docs/product-scope.md)
- [Architecture](https://github.com/tikloud/console/blob/main/docs/architecture.md)
- [Authentication and security](https://github.com/tikloud/console/blob/main/docs/authentication-security.md)
- [Data model](https://github.com/tikloud/console/blob/main/docs/data-model.md)
- [Synchronization](https://github.com/tikloud/console/blob/main/docs/synchronization.md)
- [Web interface](https://github.com/tikloud/console/blob/main/docs/web-interface.md)
- [HTTP API](https://github.com/tikloud/console/blob/main/docs/http-api.md)
- [Development](https://github.com/tikloud/console/blob/main/docs/development.md)
- [Deployment](https://github.com/tikloud/console/blob/main/docs/deployment.md)
- [ADR 0001: console architecture](https://github.com/tikloud/console/blob/main/docs/decisions/0001-console-architecture.md)

## What is decided

- Separate application repository; generated clients are consumed by tag and
  not copied into the console.
- One process serving Topcoat HTML and Axum `/api/v1`/operational endpoints.
- A framework-independent `console-core` domain layer.
- OpenStack remains authoritative; Toasty stores local state plus a refreshable
  inventory cache.
- Tokens and credentials stay server-side; browser gets only an opaque,
  HttpOnly, Secure session cookie.
- PostgreSQL for production, SQLite for local development/tests.
- Tokens, sessions, CSRF, credential encryption and background jobs are
  explicitly designed and tested before real credentials are accepted.

## What requires the compatibility spike

Before implementation starts, the console repository documents a spike to
verify:

1. Topcoat + raw Axum route composition and shared middleware in one process.
2. Topcoat session facilities with a Toasty-backed session store.
3. Toasty migrations and lease/index behavior on SQLite and PostgreSQL.
4. Existing client login/token-provider integration, refresh and a mock refresh
   cycle.
5. Topcoat asset/Tailwind build path without an unavoidable Node runtime.
6. Graceful background worker shutdown and lease recovery.

See the [console development guide](https://github.com/tikloud/console/blob/main/docs/development.md).

## Organization-level implications

When console implementation begins, the following organization work will be
needed:

- Pin released client tags (for example Keystone `v30.0.0`, Nova `v34.1.0`,
  Glance `v33.0.0`, Neutron `v29.0.0`, Cinder `v29.3.0`) and declare the
  supported OpenStack release (`2026.2`).
- Add CI, Dependabot, branch protection and security settings following the
  existing repositories.
- Decide whether console releases use independent SemVer starting at `0.1.0`
  (currently proposed) and record the supported client/OpenStack versions in
  release notes.
- Add any reusable client facade methods required by the console (for example
  project switching, token revocation or service-specific helpers) to the
  client repositories rather than duplicating them in the console.
