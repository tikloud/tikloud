# Roadmap and current state

**As of 19 December 2026**

## Completed

- Shared `openstack-core` crate with sessions, token providers, catalog endpoint
  resolution, project-scoped URL handling and OpenStack error parsing.
- OpenAPI Generator toolchain pinned to 7.28.0, with deterministic spec
  normalization and reproducible regeneration.
- Fourteen service client repositories covering all components from the selected
  OpenStack components list that had upstream OpenAPI specs:
  Keystone, Glance, Nova, Placement, Neutron, Cinder, Swift, Ironic, Octavia,
  Designate, Manila, Barbican, Magnum and Cyborg.
- Keystone authentication facade: password and application credentials,
  `X-Subject-Token` capture, caching, refresh leeway, invalidation and mock
  tests.
- Service-specific endpoint handling for Nova/Cinder project paths, Swift
  account paths and Manila's versioned endpoints.
- Per-push/pull-request CI across all 15 code repositories, including
  regeneration drift checks, format, Clippy, tests and docs.
- Weekly and manual spec-update workflows with tested automation branches and
  automatic pull request creation.
- Core dependency update workflows for Git-pinned `openstack-core`.
- Per-service versioning matching OpenStack 2026.2 service versions, validated
  by release workflows and backed by GitHub Releases.
- Repository protections, Dependabot configuration, alerts, automated security
  fixes, secret scanning and push protection.
- Console design documentation in `tikloud/console` and organization-level
  documentation in this repository.

## Near-term priorities

### 1. Console compatibility spike and first slice

The console is the next major deliverable. Start only after the spike in
[tikloud/console development](https://github.com/tikloud/console/blob/main/docs/development.md)
establishes:

- Topcoat/Axum route composition and shared middleware;
- Toasty sessions on SQLite and PostgreSQL;
- OpenStack client login/refresh integration;
- asset pipeline constraints.

Then implement foundation, read-only inventory and the first actions as scoped
in the [console product scope](https://github.com/tikloud/console/blob/main/docs/product-scope.md).

### 2. OpenStack 2026.2 spec conformance audit

The current snapshots are pinned from `gtema/openstack` codegen output and
labelled with the 2026.2 service versions. A focused audit should confirm the
spec versions and behavior against OpenStack 2026.2, especially for Nova,
Neutron, Cinder and Swift where paths, microversions and streaming matter most.
Any refreshed snapshot goes through the normal spec-update/review process.

### 3. High-level client ergonomics

Generated APIs are complete but low-level. Useful facade additions include:

- typed convenience methods for the common console operations in Nova, Glance,
  Neutron and Cinder;
- explicit microversion configuration helpers (default header and negotiation
  utilities) where services need it;
- streaming helpers for Glance/Swift/Barbican uploads and downloads, with size
  and timeout guidance;
- pagination helpers where service envelopes differ;
- additional retry/backoff helpers for read-only calls (never blind retries of
  mutating calls).

Facade methods should live in the client crates so all consumers benefit.

### 4. Live conformance and smoke tests

Add opt-in workflows or documented local harnesses against a disposable
OpenStack cloud for the core services. Pull-request CI remains mock-only. Store
any cloud credentials only as protected environment secrets and prefer
read-only smoke checks unless resources are disposable.

### 5. Core/streaming improvements

Evaluate `openstack-core` additions needed by the console:

- streaming request/response support compatible with generated clients;
- session-scoped client caching without rebuilding HTTP clients unnecessarily;
- structured token refresh invalidation workflows;
- richer endpoint discovery/version discovery if deployments need it.

## Later

### Additional OpenStack services

Add clients when a maintained OpenAPI spec is available and there is concrete
demand:

- Watcher (spec exists in codegenerator data but was outside the selected
  components list);
- any of Zun, Heat, Mistral, Zaqar, Blazar, Aodh, Trove, Freezer, Masakari,
  Storlets or other projects that gain usable specs;
- services listed outside the initial components page if explicitly selected.

### Console service modules

After the core five services are stable, add console modules for Octavia,
Ironic, Designate, Manila, Barbican, Magnum, Cyborg and Swift as outlined in the
console product scope.

### Distribution

The packages are currently consumed only through GitHub tags. Publishing to
crates.io is intentionally deferred until the API surface and release process
stabilize. Any future publication needs names, ownership, versioning and
supply-chain review.

## Known limitations and gaps

- **OpenAPI Generator limitations:** `anyOf`/`allOf`/union flattening means
  microversion-discriminated variants are not preserved as Rust sum types.
  Operations and fields remain represented, but callers may need to handle
  broader optional fields.
- **Generated surface naming:** OpenAPI Generator derives long, literal names
  from OpenStack operation IDs and paths; the facades do not yet hide all of
  them.
- **Spec provenance:** snapshots come from a third-party mirror of code
  generator output, not an official per-release OpenStack artifact.
- **No live-cloud CI:** all tests are compile/mock based by default.
- **No crates.io releases:** consumers must use Git tags.
- **Tooling languages:** generation uses a Java JAR and Python helper scripts;
  the produced libraries are Rust, but the build pipeline is polyglot.
- **Topcoat maturity:** the planned console depends on experimental Topcoat
  APIs; its UI layer is deliberately isolated to contain upgrade risk.
- **No central docs site yet:** documentation is Markdown across repositories
  and this organization repository.
- **Branch protection admin bypass:** administrators can bypass in an emergency;
  team policy should require review and restore protection after any bypass.

## Not planned

- Reimplementing OpenStack services as a Rust control plane.
- Horizon dashboard plugin compatibility.
- Auto-merging spec, dependency or Topcoat upgrade PRs.
- Running live OpenStack credentials in pull-request CI.
- Generating clients for services without a reviewable specification.
