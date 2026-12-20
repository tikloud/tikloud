# Ti Kloud documentation

This is the global documentation for **Ti Kloud**, a planned managed PaaS cloud
provider based in La Réunion. The documentation covers the product, platform
architecture, tenancy, security, public surfaces and the Rust OpenStack client
foundation used to build the platform.

## Start here

| If you want to… | Read |
|---|---|
| Understand Ti Kloud's product vision and audience | [`product.md`](product.md) · [`product.fr.md`](product.fr.md) |
| Understand Console, control plane, OpenStack and client roles | [`architecture.md`](architecture.md) |
| Understand organizations, roles, projects, quotas and resources | [`tenancy.md`](tenancy.md) |
| Review security, data location and compliance status | [`security-compliance.md`](security-compliance.md) |
| See the repository catalog and platform foundation | [`repositories.md`](repositories.md) |
| Review OpenStack infrastructure support | [`openstack-support.md`](openstack-support.md) |
| Work on the client foundation | [`development.md`](development.md) and [`automation.md`](automation.md) |
| Understand release/version policy | [`versioning.md`](versioning.md) |
| Read the roadmap | [`roadmap.md`](roadmap.md) |
| Read Console design | [`console.md`](console.md) and [tikloud/console](https://github.com/tikloud/console#documentation) |
| Read landing page design | [`landing-page.md`](landing-page.md) and [tikloud/landing-page](https://github.com/tikloud/landing-page#readme) |

## Ownership boundaries

- **Global product and platform documentation** — this repository
  (`tikloud/tikloud`).
- **Console documentation** — canonical design lives in
  [`tikloud/console`](https://github.com/tikloud/console). This repository
  summarizes the product role and links to it.
- **Landing page documentation** — canonical design lives in
  [`tikloud/landing-page`](https://github.com/tikloud/landing-page). This
  repository summarizes its role and links to it.
- **Client foundation** — `openstack-core`, generator tooling and reusable
  workflows live in [`tikloud/openstack-rust`](https://github.com/tikloud/openstack-rust);
  service-specific docs live in each `openstack-*-rs` repository.
- **Product claims, catalog, pricing and roadmap** — decided and recorded here
  before appearing on public surfaces.

## Language

Customer-facing product documentation is maintained in French and English, with
French as the primary language for La Réunion customers. Start with
[`product.fr.md`](product.fr.md) or [`product.md`](product.md). Engineering
documentation for the OpenStack client foundation is English-first.

See the language policy in the [English README](../README.md#language-policy)
or [French README](../README.fr.md#politique-linguistique).

## Status labels

- **Implemented** — present on the default branch and verified by CI.
- **Planned** — agreed direction not yet implemented.
- **Design only** — documentation exists without executable code.
- **Deferred** — intentionally outside the current scope.
- **Open decision** — needs a product/architecture decision before it can be
  described as committed.

## Conventions

- Cross-repository links use absolute GitHub URLs.
- Product-facing French and English documents stay aligned; technical
  engineering docs may be English-first.
- Never present the Console, landing page, billing, pricing, SLAs or
  certifications as available until implemented and approved.
- Update this index when adding or renaming a document.
