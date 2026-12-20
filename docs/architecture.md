# Platform architecture

## Overview

Ti Kloud is a managed PaaS provider. Its architecture separates the customer
web experience (Topcoat) from the REST API services (Axum) that own platform
logic and persistence (Toasty).

```text
Customer (French / English)
   │
   ▼
landing page (tikloud.org)          Console (console.tikloud.org)
public discovery (Topcoat or static)  Topcoat web application
   │                                   pages · forms · sessions · CSRF · UI
   │                                          │
   │                                          │ server-to-server REST + service auth
   │                                          ▼
   │                              Ti Kloud REST API services — Axum
   │                              identity · organizations · members · projects
   │                              quotas · provisioning orchestration · operations
   │                              audit · usage · encrypted service credentials
   │                                          │
   │                                          │ Toasty ORM
   │                                          ▼
   │                              PostgreSQL (platform state)
   │                                          │
   │                                          │ Rust OpenStack clients
   │                                          ▼
   │                              OpenStack infrastructure
   │                              Keystone · Nova · Neutron · Cinder · Glance · …
```

The diagram shows logical boundaries. The Axum API services are expected to
live in a separate service/repository boundary (name and deployment split to be
decided); Topcoat does not call OpenStack and does not own domain tables.

## Technology responsibilities

| Technology | Used for | Not used for |
|---|---|---|
| **Topcoat** | Customer web applications: server-rendered pages, forms, browser sessions, CSRF, assets, localized UI | REST API services, domain persistence, OpenStack calls |
| **Axum** | Ti Kloud REST API services: JSON API, service-to-service auth, domain/tenancy authority, health checks, future public API | Rendering Topcoat HTML pages |
| **Toasty** | Persistence inside Axum REST API services (accounts, organizations, projects, resources, operations, usage, audit) | Browser session storage inside Topcoat (mechanism decided separately) |
| **Tokio** | Async runtime underneath Topcoat, Axum services and background workers | — |
| **Rust OpenStack clients** | Infrastructure adapter layer used by Axum API services to call OpenStack | Direct use by Topcoat pages or browsers |
| **PostgreSQL / SQLite** | PostgreSQL production for API services; SQLite local/tests | Shared database coupling Topcoat directly to API tables |

Topcoat and Axum do not need to run in the same process or binary. They may be
deployed independently and communicate over HTTP with explicit service
authentication.

## Surfaces

### Landing page — `tikloud.org` (planned)

- Public, unauthenticated discovery site for prospective customers.
- Explains Ti Kloud, managed PaaS, La Réunion positioning, planned capabilities,
  contact/waitlist and links to Console/docs.
- Implementation option: static site or **Topcoat web application**. It does
  not need an Axum REST API service.
- Does not expose customer data, platform internals or unverified claims.
- See [`landing-page.md`](landing-page.md).

### Console — `console.tikloud.org` (planned)

- **Topcoat web application** for Ti Kloud customers.
- Renders login/sign-up, organization and project pages, forms, tables,
  operation timelines and localized content.
- Owns browser-facing concerns: web session cookie, CSRF/origin checks, form
  validation/errors, language switching (French default, English).
- Calls the Ti Kloud REST API services server-side using a service identity plus
  the acting account/organization/project context. It does not maintain a second
  copy of domain tables.
- Canonical design lives in [`tikloud/console`](https://github.com/tikloud/console).
  See [`console.md`](console.md).

### Ti Kloud REST API services — Axum (planned)

Own platform domain logic and persistence:

- **Identity:** Ti Kloud accounts, password hashes, email verification/password
  reset tokens, organization memberships, invitations; browser login is exposed
  to the Topcoat app via REST endpoints.
- **Organizations/projects:** lifecycle, slugs, roles, project access and
  quotas.
- **PaaS resources:** intent-level applications, databases and future managed
  services.
- **Provisioning/orchestration:** mapping projects to isolated OpenStack
  tenancy, service-credential vault, async operations, retries/reconciliation.
- **Usage/audit:** usage records for later billing, append-only audit, support
  tooling.
- **Future public API:** API-token authentication for customer automation on the
  same Axum services.

Axum services own Toasty models/migrations and PostgreSQL. Topcoat does not
connect to this database. OpenStack access happens only here, through the Rust
client foundation.

### OpenStack infrastructure (execution substrate)

Provides Keystone projects, compute, networking, storage, images, load
balancers and other services as needed. It is not the customer-facing product.

### Rust OpenStack client foundation (implemented)

`tikloud/openstack-rust` plus `tikloud/openstack-*-rs` provide sessions, token
providers, catalog endpoint resolution, project-scoped URLs, error parsing and
generated service APIs. They are consumed by Axum API services for provisioning
and lifecycle operations—not by Topcoat pages. Coverage/versioning:
[`openstack-support.md`](openstack-support.md), [`repositories.md`](repositories.md).

## Request/authentication flows

### Sign-in

1. Customer submits email/password to the Topcoat web app on
   `console.tikloud.org` (CSRF/Origin checked).
2. Topcoat calls the Axum identity REST API server-side with service
   authentication and the credential payload over TLS.
3. Axum verifies the password hash/account status, creates/returns a short-lived
   login result/token or signed user context (exact token design in Console/API
   docs), and records audit.
4. Topcoat establishes its own opaque browser session cookie (HttpOnly, Secure,
   `__Host-`) scoped to `console.tikloud.org`; the browser never receives an API
   service credential or authorization bearer for direct API calls.
5. Subsequent Topcoat requests resolve the browser session and call Axum with
   service auth + acting account/org/project context. Axum revalidates
   authorization against authoritative data.

Topcoat sessions may be stored in a signed/encrypted cookie or a minimal
Topcoat-side store; that choice is an implementation detail and does not move
platform domain data out of Axum/Toasty.

### Read pages

1. Browser requests page from Topcoat.
2. Topcoat resolves web session and calls one or more Axum REST endpoints with
   the user context.
3. Axum authorizes tenant scope, reads Toasty/PostgreSQL (or refreshes an active
   operation), returns localized-key-friendly DTOs.
4. Topcoat renders HTML (French/English). Caching/freshness badges displayed as
   returned by the API.

Topcoat never queries PostgreSQL/Toasty or OpenStack directly.

### Mutating actions

1. Topcoat form/action posts with CSRF/Origin checks.
2. Topcoat calls the appropriate Axum REST endpoint (organization update,
   project create, deploy application/database, etc.) with service auth and
   actor/tenant context plus idempotency key.
3. Axum authorizes, calls Toasty/PostgreSQL and orchestrates provisioning via
   Rust OpenStack clients; returns an operation/resource DTO.
4. Topcoat redirects/renders operation page and refreshes via API/UI polling.
5. Failures return safe API error code/message/request ID; Topcoat renders
   localized error. Audit/usage happen in Axum.

### Background work

Provisioning orchestration, OpenStack polling/reconciliation, usage rollups and
email sending are background workers in the Axum service layer (or a dedicated
worker deployment sharing its domain code). Topcoat background needs are
minimal (e.g. session/UI cache if any).

## Identity boundaries

- **Topcoat:** learns "this browser session is account X, currently acting in
  organization/project Y" via login flow; does not store password hashes or
  authoritative role tables.
- **Axum identity/API:** authoritative accounts, password hashes, verification/
  reset tokens, memberships, roles, invitations and service authentication.
- **Browser:** only the opaque Topcoat session cookie; no API bearer token,
  Keystone token or OpenStack credential.
- **Service-to-service:** Topcoat authenticates to Axum with mTLS or a signed
  service credential; requests carry actor/tenant context that Axum verifies
  against its own authorization data.
- **OpenStack:** Axum control-plane modules hold encrypted per-project service
  credentials; customer browsers and Topcoat never see them.

## Tenancy mapping

| Ti Kloud concept | Meaning | Backing implementation |
|---|---|---|
| Account | Human identity with credentials/security settings | Axum identity service + Toasty |
| Organization | Collaboration/management boundary | Axum API + Toasty; may map to Keystone domain later |
| Membership/role | Account permissions in organization/project | Axum API + Toasty; enforced server-side |
| Project | Isolation/quota boundary for resources | Axum API + Toasty; dedicated Keystone project |
| PaaS resource | Application, database or future managed service | Axum domain + OpenStack resources via Rust clients |
| Operation | Tracked async action | Axum + Toasty; provider request IDs; surfaced via REST |
| Usage | Metering/reporting records (billing later) | Axum + Toasty; later billing consumes |
| Browser session | Topcoat UI login state | Topcoat-owned cookie/session; not domain data |

See [`tenancy.md`](tenancy.md).

## Data ownership

- **Axum API/Toasty PostgreSQL:** Ti Kloud accounts, sessions/API tokens (if
  any server-side), organizations, members, invitations, projects, quotas,
  resource records, operations, audit, usage and encrypted service credentials.
  This is the platform source of truth after OpenStack.
- **Topcoat:** browser session state, CSRF/session references and transient UI
  state only. No duplicated organization/project/resource tables.
- **OpenStack:** actual infrastructure resources, Keystone projects/service
  accounts and quotas.
- **Landing page:** no customer/domain data; optional contact list only after
  privacy/backend design.
- Backups/DR/residency apply to the Axum PostgreSQL and secrets; Topcoat session
  store has its own minimal persistence/backup policy.

## Repository/service boundaries

| Logical component | Repository |
|---|---|
| Public landing page | `tikloud/landing-page` (static or Topcoat) |
| Console Topcoat web app | `tikloud/console` |
| Ti Kloud REST API services (Axum/Toasty) | Separate API/control-plane repository **TBD** |
| Rust OpenStack client foundation | `tikloud/openstack-rust`, `tikloud/openstack-*-rs` |
| Global product docs | `tikloud/tikloud` |

A future `tikloud/api` (name TBD) is expected for Axum REST services. Until
created, Console docs define the API contract and keep Topcoat free of domain/
OpenStack logic. No code in this documentation change.

## Non-functional requirements

- **Security:** server-side Topcoat sessions, CSRF, service-to-service auth,
  Axum-side tenant authorization, encrypted secrets, least-privilege OpenStack
  credentials, audit.
- **Reliability:** durable provisioning operations, idempotency keys, retries
  with backoff, reconciliation after crashes.
- **Observability:** request/correlation IDs propagated Topcoat→Axum, OpenStack
  request IDs stored in Axum operations, structured logs/metrics without
  secrets.
- **Accessibility/performance:** Topcoat pages meet WCAG 2.2 AA and documented
  performance budgets; Axum REST endpoints have bounded latency/timeouts.
- **Localization:** French/English customer UI/emails/public content with French
  default; repository documentation English.
- **Compliance:** data location/GDPR evidence before launch; no unearned
  certifications/SLAs.

## Open architecture decisions

1. Repository and deployment structure for Axum REST API services (e.g.
   `tikloud/api`); separate database/service identities.
2. Ti Kloud identity implementation (Axum-owned accounts vs external IdP) while
   keeping Ti Kloud account UX.
3. Topcoat browser session storage (signed/encrypted cookie vs minimal store) and
   Topcoat↔Axum login token/context protocol.
4. Organization-to-OpenStack tenancy/service-credential mapping.
5. PaaS launch catalog, orchestrator/runtime and data services.
6. Billing architecture and usage metering (deferred).
7. Topcoat/static choice for landing page and domain/DNS ownership.
8. Single La Réunion region topology, data-center partner, backups/DR.
