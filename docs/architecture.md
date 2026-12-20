# Platform architecture

## Overview

Ti Kloud is a managed PaaS provider. Its architecture separates the customer
experience from the infrastructure that runs workloads.

```text
Customer (French / English)
   │
   ▼
landing page (tikloud.org)          Console (console.tikloud.org)
public discovery                    organizations · members · projects · PaaS resources
   │                                          │
   └──────────────────┬───────────────────────┘
                      ▼
          Ti Kloud control plane / platform API
          accounts · orgs · memberships · projects · quotas
          provisioning orchestration · operations · audit · usage
          encrypted OpenStack service credentials
                      │
                      ▼
          Rust OpenStack client foundation
          openstack-core + keystone/nova/neutron/cinder/...
                      │ HTTPS
                      ▼
          OpenStack infrastructure
          Keystone · Nova · Neutron · Cinder · Glance · Octavia · ...
```

The diagram shows logical boundaries, not necessarily separate deployments or
repositories. The control-plane repository boundary is an open implementation
decision; the Console must not bypass it to call OpenStack with customer
browser credentials.

## Surfaces

### Landing page — `tikloud.org` (planned)

- Public, unauthenticated discovery site for prospective customers.
- Explains Ti Kloud, managed PaaS, the La Réunion positioning, planned
  capabilities, contact/waitlist and links to Console/docs.
- Does not expose customer data, platform internals or unverified product
  claims.
- French and English, French default. See [`landing-page.md`](landing-page.md).

### Console — `console.tikloud.org` (planned)

- Authenticated web application for Ti Kloud customers.
- Manages Ti Kloud accounts, organizations, memberships, invitations, roles,
  projects, quotas and PaaS resources.
- Server-rendered web UI using the planned Tokio/Axum/Topcoat/Toasty stack plus
  a Console backend/BFF that calls the Ti Kloud control plane.
- Billing is a later phase.
- Canonical design lives in [`tikloud/console`](https://github.com/tikloud/console).
  See [`console.md`](console.md).

### Ti Kloud control plane / platform API (planned)

Owns the platform domain and privileged operations:

- customer accounts, authentication and organization membership (or integrates
  with a dedicated identity service);
- project lifecycle, quotas and usage accounting;
- PaaS provisioning/orchestration (applications, databases and future managed
  services);
- mapping organizations/projects to isolated OpenStack projects and service
  credentials;
- operation tracking, retries/reconciliation, audit and platform administration;
- eventually a public API for automation.

It is the only layer that holds OpenStack service credentials and talks to
OpenStack on behalf of customer operations. Customer browsers never receive
Keystone tokens or infrastructure credentials.

### Rust OpenStack client foundation (implemented)

Repositories: `tikloud/openstack-rust` and `tikloud/openstack-*-rs`.

- `openstack-core` supplies sessions, token providers, catalog endpoint
  resolution, project-scoped URL handling and OpenStack error parsing.
- Service crates provide generated API operations/models plus hand-written
  facades (Keystone authentication first).
- The clients are infrastructure building blocks used by the control plane;
  customer-facing services should wrap them in intent-level control-plane
  operations rather than exposing generated APIs directly.
- Coverage and versioning: OpenStack 2026.2, 14 services, per-service versions.
  See [`openstack-support.md`](openstack-support.md) and
  [`repositories.md`](repositories.md).

### OpenStack infrastructure

Acts as the execution substrate: identity/projects, compute, networking,
block/file/object storage, images, load balancing and other services as the
control plane needs them. It is not the customer-facing product.

## Technology stack

### Customer product

The planned Console and, if selected, landing page use the Rust ecosystem:

| Technology | Role |
|---|---|
| **Tokio** | Async runtime, background jobs, graceful shutdown |
| **Axum** | HTTP layer, JSON API for the Console, health/operational endpoints |
| **Topcoat** | Server-rendered reactive UI, routing and assets (pre-1.0; pinned) |
| **Toasty** | Persistence for Console and, where chosen, control-plane data |
| **PostgreSQL** | Production database; SQLite for local tests/development |
| **Rust OpenStack clients** | Typed access to OpenStack from the control plane |

Topcoat/Axum exact composition, Toasty portability and background-job details
are validated in the Console compatibility spike.

### Language and localization

- Customer-facing UI, landing content and public product copy are bilingual
  **French + English**, French default; repository documentation is English.
- Use i18n-ready message catalogs and locale-aware formatting (EUR, dates,
  `Indian/Reunion`, UTC+4).
- English URL/content structure for the landing page is decided with hosting;
  French is the canonical default experience.
- User-facing emails (verification, invitations, password reset,
  provisioning notifications) are bilingual.

## Identity and access

- **Customers** authenticate with a Ti Kloud account. They do not receive
  Keystone accounts or tokens as part of the normal experience.
- Console sessions are server-side and identified by an opaque cookie scoped to
  `console.tikloud.org`; the browser never stores bearer tokens.
- Console authorization uses organization roles and project membership scopes,
  then the control plane enforces access to projects/resources.
- The control plane uses a separate identity for OpenStack: per-tenant/project
  service credentials with least privilege, stored encrypted and rotated, or an
  equivalent scoped service-account mechanism. These credentials never leave
  the platform boundary.
- Organization SSO/OIDC/SAML and MFA are planned extensions; passwords/sessions
  are designed to be replaceable by external identity.

Detailed Console security is in
[tikloud/console authentication and security](https://github.com/tikloud/console/blob/main/docs/authentication-security.md)
(rewritten as part of the Console product direction).

## Tenancy mapping

| Ti Kloud concept | Meaning | OpenStack mapping (planned) |
|---|---|---|
| Account | Human identity with login/security settings | No direct Keystone user required for the customer; mapped internally for platform identity |
| Organization | Billing/management boundary and member container (billing later) | May map to a Keystone domain or platform-owned grouping; decision open |
| Membership / role | Which account belongs to an organization and what it may do | Enforced by Ti Kloud control plane; not a copy of OpenStack policy |
| Project | Isolation and quota boundary for resources | Dedicated Keystone project (tenant) and per-project service credentials |
| PaaS resource | Application, database or future managed service | One or more OpenStack resources orchestrated by the control plane |
| Quota | Ti Kloud limit visible to customers | Enforced by platform and backed by OpenStack quotas where applicable |
| Operation | Tracked asynchronous action | Control-plane workflow driving OpenStack calls; OpenStack request IDs recorded |
| Usage | Metering/reporting records (billing later) | Derived from platform lifecycle data and OpenStack usage where available |

Every resource belongs to exactly one project. Organization-level roles do not
automatically grant direct OpenStack access. See [`tenancy.md`](tenancy.md).

## Key flows

### Sign-up and organization onboarding

1. Visitor creates a Ti Kloud account on `console.tikloud.org` (FR/EN).
2. Email verification and optional organization creation.
3. Owner invites members; invitations carry roles and expiry.
4. Owner creates a project; control plane allocates internal tenancy/quota.

### Resource provisioning

1. Customer submits an intent-level action in Console (e.g. create an
   application/database).
2. Console authenticates the session, checks organization/project role and
   calls the control plane API.
3. Control plane validates quota, creates an operation, selects internal
   OpenStack project credentials and uses Rust clients to provision.
4. Console shows the operation timeline and pending resource; workers poll and
   reconcile until terminal state.
5. Failures surface with a clear message and request ID; usage/audit records are
   updated.

### Billing (later)

Usage records and plan information are designed for a later billing phase.
No payment, invoice or pricing functionality is presented in Console/public
docs until implemented and legally reviewed.

## Data boundaries

- **Console database:** accounts navigation data, organizations, memberships,
  projects, operations views, preferences, sessions, encrypted tokens/secrets
  needed by Console; no raw OpenStack credentials in browser.
- **Control-plane database:** authoritative platform tenancy, project mappings,
  quotas, operations, provisioning state, encrypted OpenStack service
  credentials, usage and audit. Onboarding/membership data may be split between
  Console identity service and control plane; decide in implementation.
- **OpenStack:** actual infrastructure resources, Keystone projects/service
  accounts, quotas and service state.
- **Caches:** projections are disposable and scoped by organization/project.
- **Data residency:** production data should be hosted in the chosen La Réunion
  / EU environment; final topology and backup locations require legal/technical
  approval before launch.

## Repository boundaries

| Repository | Layer |
|---|---|
| `tikloud/tikloud` | Product/architecture documentation |
| `tikloud/console` | Console application and Console API |
| `tikloud/landing-page` | Public discovery site |
| `tikloud/openstack-rust` | Shared client core + tooling |
| `tikloud/openstack-*-rs` | OpenStack service clients |

A future repository may host the control plane/platform API. Until that
decision, Console docs must keep the control-plane boundary explicit and avoid
coupling UI code directly to OpenStack clients or credentials.

## Non-functional requirements

- **Security:** server-side sessions, CSRF, encrypted secrets, tenant isolation
  tests, least-privilege service credentials, audit trails.
- **Reliability:** durable operations, idempotent provisioning steps where
  possible, retries with backoff, reconciliation after crashes.
- **Observability:** structured logs with org/project/operation IDs, OpenStack
  request IDs, queue/operation metrics, no secrets.
- **Accessibility/performance:** Console and landing meet WCAG 2.2 AA and
  documented performance budgets (see each repo's docs).
- **Localization:** French/English parity for customer-facing surfaces.
- **Compliance:** privacy/GDPR design and data-location evidence before launch.

## Open architecture decisions

1. Exact control-plane repository/deployment split from Console.
2. Identity implementation: build Ti Kloud accounts in Console/identity service
   vs adopt an OIDC provider; both must expose only Ti Kloud accounts to users.
3. How organizations map to Keystone domains/projects and service credentials.
4. PaaS runtime/orchestrator design (applications/containers/databases).
5. Billing architecture and usage metering (deferred).
6. Landing/Console hosting stack and domain/DNS ownership.
7. Single La Réunion region topology, data-center partner, backups and DR.
