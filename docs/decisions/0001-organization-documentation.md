# ADR 0001: Global documentation boundary

- **Status:** Accepted (updated 2026-12-20)
- **Date:** 2026-12-19

## Context

Ti Kloud is a managed PaaS cloud provider based in La Réunion. Its documentation
spans global product/platform docs, a customer Console, a public landing page
and an implemented Rust OpenStack client foundation.

`tikloud/tikloud` shares its name with the organization and is the natural home
for global project documentation. The Console and landing page maintain detailed
design documentation for their own surfaces. Copying those documents into
`tikloud/tikloud` would create drift and blur ownership; keeping everything only
in product repos would leave no unified product, tenancy, security and roadmap
reference.

## Decision

1. **`tikloud/tikloud` holds the global Ti Kloud documentation:** product
   vision, platform architecture, tenancy, security/compliance, public-surface
   summaries, repository catalog, client foundation support/versioning,
   engineering guides and roadmap.
2. **`tikloud/console` owns Console product and design documentation** for
   `console.tikloud.org`; `tikloud/tikloud` summarizes and links to it.
3. **`tikloud/landing-page` owns landing-page content/design documentation**
   for `tikloud.org`; `tikloud/tikloud` summarizes and links to it.
4. **Service repositories own service-specific client documentation.**
5. Product facts (catalog, pricing, status, legal wording) are recorded in
   global docs before appearing on public surfaces.
6. Organization docs use absolute GitHub URLs for cross-repository links and do
   not duplicate service-specific usage.

## Consequences

- Readers have one starting point for what Ti Kloud is and how its repositories
  relate.
- Console/landing design updates happen in their repos; product/roadmap changes
  must propagate to the global summary and public-surface maintenance
  checklists.
- Public claims require review in both French and English.
- Service READMEs remain authoritative for client usage.
