# Console

**Repository:** <https://github.com/tikloud/console>  
**Planned address:** <https://console.tikloud.org>  
**Status:** design documentation only — no application code yet

The Console is the Ti Kloud web application where customers manage their
organizations, members, projects and PaaS resources. It is the primary
authenticated product surface for Ti Kloud.

## What the Console is

- A multi-tenant SaaS web application for **Ti Kloud accounts**.
- The place to create an organization, invite members, manage roles, create and
  switch projects, view quotas/usage and deploy/manage PaaS resources.
- Bilingual **French + English**, with French as the default customer
  experience.
- A **Topcoat** web application that calls the Ti Kloud **Axum REST API**
  services server-side. Topcoat owns pages, forms, browser sessions and CSRF;
  Axum owns identity/tenancy/provisioning logic and Toasty persistence.
  OpenStack is not exposed directly to customers, and Topcoat has no domain
  database tables.

## What the Console is not

- Not a generic Horizon clone or raw OpenStack dashboard where users log in with
  Keystone credentials.
- Not the Ti Kloud REST API/control plane or public automation API; it calls the
  Axum REST API services over HTTP with service authentication. It is not a BFF
  bundled inside the API process.
- Not a billing system in the first release; billing is a later phase.
- Not implemented yet—do not treat any Console URL, feature or screenshot as
  available until the repository and product docs say otherwise.

## Planned product areas

1. **Account and authentication** — Ti Kloud sign-up/login, email verification,
   password reset, sessions, language preference.
2. **Organizations** — create/select organization, members, invitations, roles,
   settings, audit/activity.
3. **Projects** — create/switch projects, overview, quotas, usage.
4. **PaaS resources** — applications/containers and managed databases as the
   launch catalog is defined; resource details, operations and lifecycle
   actions.
5. **Operations/activity** — follow asynchronous provisioning and failures with
   request IDs.
6. **Billing (later)** — plans, payment methods, invoices and usage once the
   billing phase is designed and legally reviewed.

## Canonical documentation

All Console product, architecture, data, UI and deployment documentation lives
in the Console repository:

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
- [ADR 0001: Console architecture](https://github.com/tikloud/console/blob/main/docs/decisions/0001-console-architecture.md)

## Organization-level dependencies

Console depends on the control plane for organization/project provisioning,
quotas, PaaS orchestration and OpenStack access. It consumes Ti Kloud's Rust
OpenStack clients only through that platform boundary, and relies on the
client foundation for future control-plane implementation rather than embedding
OpenStack calls in browser-facing code.

Related organization docs:

- [Platform architecture](architecture.md)
- [Tenancy model](tenancy.md)
- [Security and compliance](security-compliance.md)
- [Landing page summary](landing-page.md)
