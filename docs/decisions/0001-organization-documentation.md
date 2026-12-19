# ADR 0001: Organization documentation boundary

- **Status:** Accepted
- **Date:** 2026-12-19

## Context

The organization has a growing set of repositories: shared tooling/core,
fourteen generated service clients and a planned console application. The
repository `tikloud/tikloud` shares its name with the organization and is the
natural home for organization-wide documentation. The console repository also
maintains detailed design documents for its own architecture and planned
implementation.

Copying console design documents into `tikloud/tikloud` would create two copies
that drift and blur which repository owns product-specific decisions. Keeping
all documentation only in product repositories would leave no single map of the
organization's repositories, versioning and automation.

## Decision

1. **`tikloud/tikloud` holds the main organization documentation:**
   repository catalog, cross-repository architecture, OpenStack release support,
   release/versioning rules, development and automation guides, security
   practices and roadmap.
2. **Each service repository owns its service-specific documentation:**
   usage, examples, endpoint notes and its pinned spec/provenance.
3. **`tikloud/console` owns console product and design documentation.**
   `tikloud/tikloud` only summarizes the console and links to the canonical
   documents.
4. Organization documents link to external repositories using absolute GitHub
   URLs and avoid duplicating service-specific details.
5. The earlier mirrored copy of the console docs in `tikloud/tikloud` was
   removed when the main organization documentation was introduced.

## Consequences

- Readers have one starting point for how repositories relate and how releases
  work.
- Console design changes require updates only in `tikloud/console`; only major
  status/roadmap changes need synchronization with the organization summary.
- Cross-repository changes (new service, release policy, automation change) must
  update the relevant organization document in the same change window.
- Service READMEs remain authoritative for service-specific usage.
- Links across repositories may break if repositories are renamed or made
  private; the organization docs should be updated with such changes.
