# Roadmap and current state

**As of 20 December 2026**

Ti Kloud is pre-launch. This roadmap separates the implemented OpenStack client
foundation from the product work still required to operate a managed PaaS
provider.

## Current state

### Implemented

- `openstack-core`: sessions, token providers, catalog endpoint discovery,
  project-scoped URL handling and OpenStack error parsing.
- Pinned OpenAPI Generator 7.28.0 toolchain with deterministic normalization,
  regeneration drift checks and reusable CI/spec-update/core-update/release
  workflows.
- 14 service clients targeting OpenStack 2026.2 (Hibiscus), versioned with their
  upstream service versions and released through GitHub Releases:
  Keystone, Glance, Nova, Placement, Neutron, Cinder, Swift, Ironic, Octavia,
  Designate, Manila, Barbican, Magnum and Cyborg.
- Keystone authentication facade and service-specific endpoint handling.
- Repository protections, Dependabot, security alerts, secret scanning and
  automatic spec-update pull requests.

The client foundation is an internal building block. Its existence does not
mean the Ti Kloud PaaS or Console is available.

### Design only

- Ti Kloud product definition and tenancy documented in this repository.
- Console at `console.tikloud.org` (in `tikloud/console`).
- Landing page at `tikloud.org` (in `tikloud/landing-page`).
- Bilingual French/English product and public copy outlines.

### Open decisions

- Exact launch PaaS catalog and service names.
- Control-plane repository/deployment boundary.
- Ti Kloud account/identity implementation and organization-to-OpenStack
  tenancy mapping.
- Hosting/data-center and backup topology in La Réunion/EU.
- Legal entity, pricing, plans, SLAs and certifications.

## Phase 1 — Product foundation and public explanation

**Goal:** agree what Ti Kloud sells, to whom and how it is described.

- [x] Document Ti Kloud mission, target customers and managed PaaS direction.
- [x] Document organization/project tenancy, roles and planned resource model.
- [x] Define Console and landing-page scope and bilingual FR/EN approach.
- [x] Record security/data-location design goals and compliance non-claims.
- [ ] Decide exact launch PaaS catalog, names and customer-facing capability
      boundaries.
- [ ] Decide legal entity, terms, privacy policy/DPA and contact/waitlist
      destination.
- [ ] Confirm domains (`tikloud.org`, `console.tikloud.org`) and DNS ownership.
- [ ] Choose landing-page stack/hosting and Console compatibility-spike scope.

## Phase 2 — Console and control-plane foundation

**Goal:** a user can create a Ti Kloud account, organization and project.

- Identity: Ti Kloud accounts, email verification, login/logout, password reset,
  session security, French/English preferences.
- Organizations: create organization, invitations, membership roles, audit.
- Projects: create/switch projects, quota placeholders, project overview and
  activity.
- REST API services: create the Axum API service(s) and Toasty/PostgreSQL models
  for identity, organizations, projects, quotas and operations; implement
  service authentication and encrypted service credentials.
- Topcoat web application: Console pages/forms/sessions/CSRF consuming the Axum
  REST API; separate compatibility spike for browser sessions, CSRF, i18n and
  deployment at `console.tikloud.org`.
- Topcoat↔Axum login/context protocol and browser-session storage decision.
- Infrastructure mapping: provision isolated OpenStack project/tenancy and
  scoped service credentials per Ti Kloud project.
- No Console BFF/domain database: Topcoat owns no domain tables and does not
  call OpenStack directly; no billing, no raw OpenStack resource pages, no
  customer Keystone UX.
- No billing, no raw OpenStack resource pages, no customer Keystone UX.

## Phase 3 — Managed PaaS MVP

**Goal:** deliver the first real PaaS capabilities through the Console.

The catalog is not final. Candidate deliverables:

- applications/containers deployed through an intent-level workflow;
- managed database service(s) with lifecycle, connection info and operations;
- quotas and usage visibility per project;
- asynchronous operations with timeline, errors and request IDs;
- backup/restore and scaling only where the chosen service supports them;
- bilingual UI, emails and public product content;
- audit, admin/support tooling and operational runbooks.

Before release, define the service catalog, limits, pricing/availability status
and customer-facing docs.

## Phase 4 — Public launch surfaces

- Build and deploy the bilingual landing page at `tikloud.org`.
- Publish product docs, FAQ, contact/waitlist or Console CTAs reflecting real
  availability.
- Launch `console.tikloud.org` with onboarding for the supported PaaS catalog.
- Publish status/incident communication, terms/privacy documents and support
  channels.
- Measure accessibility/performance and verify all claims/links.

## Phase 5 — Billing and account growth (later)

- Plans, subscriptions, payment methods, invoices and usage-based billing as
  decided.
- Quota increases, trial/free tier if offered.
- Organization billing roles and notifications.

## Phase 6 — Expansion (later)

- Organization SSO/OIDC/SAML and advanced MFA.
- More managed services (caches, queues, object storage, etc.) driven by
  customer demand.
- Additional regions/zones and disaster recovery.
- Public automation API/CLI/SDK for Ti Kloud (separate from the internal
  OpenStack client foundation).
- Organization-level reporting, budgets, alerts and exports.

## Known gaps and risks

- **No control-plane or Console code exists yet.** The largest delivery risk is
  turning the tenancy, identity and provisioning architecture into a secure
  multi-tenant service.
- **Catalog/pricing undefined.** Landing and Console copy must not invent
  offerings or prices.
- **Data residency needs validation.** La Réunion hosting, backups, support
  access and legal terms need concrete partners and review before public
  commitments.
- **Topcoat/Toasty maturity.** Console UI and persistence rely on evolving
  pre-1.0/young libraries; isolate UI behind the web layer and run the
  compatibility spike.
- **OpenStack client gaps.** Generated APIs flatten union types and do not yet
  provide all high-level orchestration needed by provisioning; add facade
  methods in client repos where useful.
- **Spec provenance.** Current snapshots are pinned from codegen output;
  conformance with real 2026.2 deployments needs live/opt-in testing.
- **No live-cloud CI or production operations yet.** No SLA, uptime history or
  support commitments exist.
- **Bilingual content debt.** Every customer-facing feature and legal text must
  ship with both French and English reviewed versions.

## Not planned

- Reimplementing OpenStack services as a Rust control plane.
- Exposing raw OpenStack dashboards/credentials as the customer product.
- Horizon plugin compatibility.
- Launching multiple regions before the La Réunion base is proven.
- Announcing unearned certifications, SLAs or official OpenStack affiliation.
- Auto-merging spec, dependency or Topcoat upgrade PRs.

## Immediate next steps

1. Review and approve the Ti Kloud product/tenancy/security documents.
2. Decide the control-plane boundary and Ti Kloud identity approach.
3. Confirm the launch PaaS catalog candidates and legal entity/contact
   destination.
4. Choose landing hosting/stack, define the Axum REST API contract and start
   separate Topcoat and Axum/Toasty compatibility spikes.
