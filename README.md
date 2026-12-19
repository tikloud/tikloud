# Tikloud

Main documentation for the **Tikloud** organization: Rust software for working
with OpenStack, including typed API clients, shared client infrastructure,
automation and the design of a Horizon-style console.

> Tikloud is an independent organization. It is not an official OpenStack
> project. OpenStack is a registered trademark of the OpenInfra Foundation.

## What Tikloud builds

| Area | Status | Location |
|---|---|---|
| **Rust clients for OpenStack APIs** | Implemented and released for 14 services | `tikloud/openstack-*-rs` repositories |
| **Shared client foundation and generator tooling** | Implemented and released | [`tikloud/openstack-rust`](https://github.com/tikloud/openstack-rust) |
| **Automation** | CI, spec refresh, core update, releases, Dependabot and repository protections | Per repository |
| **Rust console** | Design documentation only; no application code yet | [`tikloud/console`](https://github.com/tikloud/console) |

The client repositories target OpenStack **2026.2 (Hibiscus)** and are versioned
with the corresponding upstream OpenStack service versions.

## Repository map

| Repository | Purpose | Release |
|---|---|---|
| [`openstack-rust`](https://github.com/tikloud/openstack-rust) | `openstack-core`, OpenAPI Generator tooling, templates and reusable workflows | `v2026.2.0` |
| [`openstack-keystone-rs`](https://github.com/tikloud/openstack-keystone-rs) | Identity API client and authentication | `v30.0.0` |
| [`openstack-glance-rs`](https://github.com/tikloud/openstack-glance-rs) | Image API client | `v33.0.0` |
| [`openstack-nova-rs`](https://github.com/tikloud/openstack-nova-rs) | Compute API client | `v34.1.0` |
| [`openstack-placement-rs`](https://github.com/tikloud/openstack-placement-rs) | Placement API client | `v16.0.0` |
| [`openstack-neutron-rs`](https://github.com/tikloud/openstack-neutron-rs) | Networking API client | `v29.0.0` |
| [`openstack-cinder-rs`](https://github.com/tikloud/openstack-cinder-rs) | Block Storage API client | `v29.3.0` |
| [`openstack-swift-rs`](https://github.com/tikloud/openstack-swift-rs) | Object Storage API client | `v2.38.3` |
| [`openstack-ironic-rs`](https://github.com/tikloud/openstack-ironic-rs) | Bare Metal API client | `v39.1.0` |
| [`openstack-octavia-rs`](https://github.com/tikloud/openstack-octavia-rs) | Load Balancer API client | `v19.0.0` |
| [`openstack-designate-rs`](https://github.com/tikloud/openstack-designate-rs) | DNS API client | `v23.0.0` |
| [`openstack-manila-rs`](https://github.com/tikloud/openstack-manila-rs) | Shared File Systems API client | `v23.0.2` |
| [`openstack-barbican-rs`](https://github.com/tikloud/openstack-barbican-rs) | Key Manager API client | `v23.0.0` |
| [`openstack-magnum-rs`](https://github.com/tikloud/openstack-magnum-rs) | Container Infrastructure Management API client | `v23.0.0` |
| [`openstack-cyborg-rs`](https://github.com/tikloud/openstack-cyborg-rs) | Accelerator Lifecycle Management API client | `v17.0.1` |
| [`console`](https://github.com/tikloud/console) | Design documentation for a Horizon-style console using Tokio, Axum, Topcoat and Toasty | Design phase |

Detailed descriptions, dependencies and ownership are in
[`docs/repositories.md`](docs/repositories.md).

## Architecture at a glance

```text
                      ┌──────────────────────────────────────┐
  Applications        │  tikloud/console (planned)           │
  and services        │  Topcoat + Axum + Toasty + Tokio     │
                      └──────────────────┬───────────────────┘
                                         │
                      ┌──────────────────▼───────────────────┐
  Service clients     │  openstack-nova / glance / neutron   │
                      │  keystone / cinder / ...             │
                      └──────────────────┬───────────────────┘
                                         │
                      ┌──────────────────▼───────────────────┐
  Shared foundation   │  openstack-core                      │
                      │  sessions · tokens · catalog · errors │
                      └──────────────────┬───────────────────┘
                                         │ HTTPS
                                         ▼
                              OpenStack service APIs
```

`openstack-core` owns transport-independent session, token-provider, catalog,
endpoint and error primitives. Each service repository adds generated
OpenAPI models/operations plus a small hand-written facade. The console is a
separate planned application that composes those clients with Axum, Topcoat and
Toasty.

See [`docs/architecture.md`](docs/architecture.md).

## Using the clients

Client crates are distributed through GitHub tags, not crates.io. A consumer
adds `openstack-core` plus the service clients it needs:

```toml
[dependencies]
openstack-core = { git = "https://github.com/tikloud/openstack-rust", tag = "v2026.2.0" }
openstack-keystone = { git = "https://github.com/tikloud/openstack-keystone-rs", tag = "v30.0.0" }
openstack-nova = { git = "https://github.com/tikloud/openstack-nova-rs", tag = "v34.1.0" }
openstack-glance = { git = "https://github.com/tikloud/openstack-glance-rs", tag = "v33.0.0" }
```

`openstack-keystone` provides `KeystoneAuth` for password and
application-credential authentication. Other clients use a shared
`Session`/`TokenProvider` from `openstack-core`; they do not depend on the
generated Keystone crate. Examples and service-specific endpoint notes are in
each client repository's README.

## Documentation

| Document | Contents |
|---|---|
| [`docs/README.md`](docs/README.md) | Documentation index and audience |
| [`docs/repositories.md`](docs/repositories.md) | Repository catalog, packages, releases and dependency relationships |
| [`docs/architecture.md`](docs/architecture.md) | Client stack layering, authentication, generation and console context |
| [`docs/openstack-support.md`](docs/openstack-support.md) | Supported OpenStack release, covered services, spec provenance and exclusions |
| [`docs/versioning.md`](docs/versioning.md) | Per-service versioning, release validation, tags and client revisions |
| [`docs/development.md`](docs/development.md) | Local builds, regeneration, adding services, testing and workflow pins |
| [`docs/automation.md`](docs/automation.md) | CI, spec updates, core updates, releases, Dependabot and branch protections |
| [`docs/console.md`](docs/console.md) | Console summary and link to its canonical documentation |
| [`docs/security.md`](docs/security.md) | Security model, repository hardening, credentials and supply chain |
| [`docs/roadmap.md`](docs/roadmap.md) | Current state, next steps and deferred scope |
| [`docs/decisions/0001-organization-documentation.md`](docs/decisions/0001-organization-documentation.md) | Why this repository holds organization-level docs and `console` holds its own |
| [`SECURITY.md`](SECURITY.md) | Vulnerability reporting |

Per-service details remain in each service repository, especially its README,
pinned spec and generation configuration. Console design details live in
[`tikloud/console`](https://github.com/tikloud/console), not here.

## Current status

As of 19 December 2026:

- 14 service clients and the shared foundation are public, CI-green and
  released for OpenStack 2026.2.
- Each service release uses its upstream OpenStack service version (for example
  Nova `v34.1.0`, Keystone `v30.0.0`). The shared foundation is `v2026.2.0`.
- Spec refresh, core update and release workflows are operational; the first
  automatic spec-update pull request was verified.
- Branch protection, Dependabot alerts, automated security fixes, secret
  scanning and push protection are enabled on the client repositories.
- `tikloud/console` contains design documentation only; implementation starts
  after its compatibility spike.

See [`docs/roadmap.md`](docs/roadmap.md) for what comes next.

## Contributing and security

- Read [`docs/development.md`](docs/development.md) before changing generated
  clients or shared workflows.
- Do not hand-edit generated files under `src/apis` or `src/models`; change the
  spec normalization, generator configuration or hand-written facade instead.
- Report vulnerabilities privately as described in [`SECURITY.md`](SECURITY.md).

## License

Apache-2.0.
