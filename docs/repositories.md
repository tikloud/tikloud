# Repositories

This catalog lists the public repositories in the `tikloud` organization and
how they fit into the Ti Kloud platform. All are Apache-2.0.

## Product repositories

| Repository | Role | Status |
|---|---|---|
| [`tikloud/tikloud`](https://github.com/tikloud/tikloud) | Global Ti Kloud product, platform, tenancy, security and engineering documentation | Living docs |
| [`tikloud/console`](https://github.com/tikloud/console) | Topcoat customer web application for `console.tikloud.org`: organizations, members, projects and PaaS resources | Design docs only |
| [`tikloud/landing-page`](https://github.com/tikloud/landing-page) | Public Ti Kloud discovery site (planned `tikloud.org`; static or Topcoat) | Design docs only |
| Ti Kloud REST API services (Axum + Toasty) | Platform identity, tenancy, provisioning, operations, usage and audit API consumed by Console | Repository/name TBD |

The Console Topcoat web app, landing page and future Axum REST API services will
receive independent application versions and CI when implementation begins.
They are not described as OpenStack clients.

## Platform foundation

### `openstack-rust` — shared core, generation tooling and workflows

- **URL:** <https://github.com/tikloud/openstack-rust>
- **Release:** `v2026.2.0`
- **Crate:** `openstack-core`

`openstack-core` is used by the future Axum Ti Kloud REST API services
(control plane) to talk to OpenStack. Topcoat never calls OpenStack directly. It provides:

- `Session` with service-catalog endpoint discovery, interface/region selection
  and endpoint overrides;
- `TokenProvider`/`AccessToken` with secret redaction, expiry and catalog
  metadata;
- project-scoped base URL helpers for Nova and Cinder;
- `ApiError` parsing with status, title, message, code and request ID;
- HTTP client construction with `X-Auth-Token` as a default header;
- static token support for tests and service-to-service flows.

Tooling in the repository includes deterministic spec normalization, OpenAPI
Generator regeneration, service scaffolding, release/version manifests and the
reusable CI/spec-update/core-update/release workflows used by the client repos.

### Service clients

These crates provide typed access to OpenStack APIs for the platform. They are
not the Ti Kloud customer API; customers interact with Ti Kloud organizations,
projects and PaaS resources through the Console/platform.

| Repository | Crate | OpenStack service | Catalog type(s) | 2026.2 release |
|---|---|---|---|---|
| [`openstack-keystone-rs`](https://github.com/tikloud/openstack-keystone-rs) | `openstack-keystone` | Identity (Keystone) | `identity` | `v30.0.0` |
| [`openstack-glance-rs`](https://github.com/tikloud/openstack-glance-rs) | `openstack-glance` | Image (Glance) | `image` | `v33.0.0` |
| [`openstack-nova-rs`](https://github.com/tikloud/openstack-nova-rs) | `openstack-nova` | Compute (Nova) | `compute` | `v34.1.0` |
| [`openstack-placement-rs`](https://github.com/tikloud/openstack-placement-rs) | `openstack-placement` | Placement | `placement` | `v16.0.0` |
| [`openstack-neutron-rs`](https://github.com/tikloud/openstack-neutron-rs) | `openstack-neutron` | Networking (Neutron) | `network` | `v29.0.0` |
| [`openstack-cinder-rs`](https://github.com/tikloud/openstack-cinder-rs) | `openstack-cinder` | Block Storage (Cinder) | `volumev3`, `block-storage` | `v29.3.0` |
| [`openstack-swift-rs`](https://github.com/tikloud/openstack-swift-rs) | `openstack-swift` | Object Storage (Swift) | `object-store` | `v2.38.3` |
| [`openstack-ironic-rs`](https://github.com/tikloud/openstack-ironic-rs) | `openstack-ironic` | Bare Metal (Ironic) | `baremetal` | `v39.1.0` |
| [`openstack-octavia-rs`](https://github.com/tikloud/openstack-octavia-rs) | `openstack-octavia` | Load Balancer (Octavia) | `load-balancer` | `v19.0.0` |
| [`openstack-designate-rs`](https://github.com/tikloud/openstack-designate-rs) | `openstack-designate` | DNS (Designate) | `dns` | `v23.0.0` |
| [`openstack-manila-rs`](https://github.com/tikloud/openstack-manila-rs) | `openstack-manila` | Shared File Systems (Manila) | `sharev2`, `shared-file-system` | `v23.0.2` |
| [`openstack-barbican-rs`](https://github.com/tikloud/openstack-barbican-rs) | `openstack-barbican` | Key Manager (Barbican) | `key-manager` | `v23.0.0` |
| [`openstack-magnum-rs`](https://github.com/tikloud/openstack-magnum-rs) | `openstack-magnum` | Container Infrastructure Management (Magnum) | `container-infrastructure-management` | `v23.0.0` |
| [`openstack-cyborg-rs`](https://github.com/tikloud/openstack-cyborg-rs) | `openstack-cyborg` | Accelerator Lifecycle Management (Cyborg) | `accelerator` | `v17.0.1` |

Versions are the upstream OpenStack service releases in OpenStack 2026.2
(Hibiscus). See [`versioning.md`](versioning.md) and
[`openstack-support.md`](openstack-support.md).

### Special client behavior

- **Keystone** provides `auth::KeystoneAuth` (password and application
  credentials, `X-Subject-Token` capture, caching, invalidation) intended for
  platform services—not for browser sessions.
- **Nova and Cinder** generated paths omit `/v2.1/{project_id}` and
  `/v3/{project_id}`; clients insert the project ID into the base URL.
- **Swift** resolves the service root because the catalog endpoint includes the
  account; generated operations accept `{account}`.
- **Manila** uses the versioned/project-scoped catalog endpoint unchanged.

Generated modules are exposed as the complete raw surface; the hand-written
`Client` facade adds authenticated configuration. Generated code is never edited
by hand.

## Dependency relationships

```text
openstack-keystone-rs ─┐
openstack-glance-rs ───┤
openstack-nova-rs ─────┤
openstack-placement-rs ┤
openstack-neutron-rs ──┤
openstack-cinder-rs ───┤
openstack-swift-rs ────┼──► openstack-core (tag v2026.2.0)
openstack-ironic-rs ───┤       in tikloud/openstack-rust
openstack-octavia-rs ──┤
openstack-designate-rs ┤
openstack-manila-rs ───┤
openstack-barbican-rs ─┤
openstack-magnum-rs ───┤
openstack-cyborg-rs ───┘

Axum REST API services ──► selected clients + openstack-core
```

- A future Ti Kloud control plane is the expected consumer of the clients for
  provisioning and lifecycle operations.
- Service crates depend on `openstack-core` by release tag and do not vendor it.
- Other service crates do not depend on the generated Keystone crate;
  applications that need auth add `openstack-keystone` and use its
  `KeystoneAuth` as an `openstack_core::TokenProvider`.

## Standard client repository layout

```text
openstack-<service>-rs/
├── Cargo.toml                  # Hand-owned version, metadata and dependencies
├── Cargo.lock
├── README.md
├── LICENSE
├── spec/
│   ├── openapi.yaml            # Vendored upstream snapshot
│   └── upstream.json           # Provenance and OpenStack mapping
├── src/
│   ├── lib.rs                  # Hand-written exports
│   ├── client.rs               # Session → generated Configuration
│   ├── apis/                   # Generated; never hand-edited
│   └── models/                 # Generated; never hand-edited
├── examples/
├── tests/
└── .github/
    ├── dependabot.yml
    └── workflows/
        ├── ci.yml
        ├── spec-update.yml
        ├── core-update.yml
        └── release.yml
```

Keystone adds `src/auth.rs` and auth tests; Glance, Swift and Barbican include
streaming/upload dependencies. The Console and landing page have their own
documentation-first layouts and will gain code/build files only when
implementation starts.
