# Repositories

This catalog describes the public repositories in the `tikloud` organization
and how they relate. All are Apache-2.0.

## Shared foundation

### `openstack-rust`

- **URL:** <https://github.com/tikloud/openstack-rust>
- **Release:** `v2026.2.0`
- **Crate:** `openstack-core`
- **Role:** Shared runtime primitives, client generation tooling, templates and
  reusable GitHub Actions workflows.

`openstack-core` provides:

- `Session` with endpoint discovery, interface/region selection and endpoint
  overrides;
- `TokenProvider` and `AccessToken` with secret redaction, expiry and catalog
  metadata;
- `StaticTokenProvider` for pre-acquired tokens;
- project-scoped base URL helpers used by Nova and Cinder;
- `ApiError` parsing with status, title, message, code and request ID;
- HTTP client construction with `X-Auth-Token` as a default header.

The repository also contains:

- `tooling/normalize_spec.py` — deterministic normalization of OpenStack's
  OpenAPI 3.1 output for OpenAPI Generator's Rust target;
- `tooling/generate_service.py` — regenerates `src/apis` and `src/models`;
- `tooling/openstack-release.json` — OpenStack release and service-version
  mapping;
- `tooling/services.json` — repository, crate, service type, base URL mode and
  upstream spec path for each service;
- `tooling/scaffold_service.py` — creates a service repository from the shared
  template;
- `tooling/update_spec.py` and `tooling/update_core_ref.py` — automation helpers;
- reusable `service-ci`, `service-spec-update`, `service-core-update` and
  `service-release` workflows.

## Service clients

Each service repository contains a public crate, generated modules under
`src/apis` and `src/models`, a hand-written `Client` facade in `src/client.rs`,
tests, examples, a pinned spec and its own automation.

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

Service versions above are the upstream OpenStack service releases in
OpenStack 2026.2 (Hibiscus). See [`versioning.md`](versioning.md).

### Special facade behavior

- **Keystone** adds `auth::KeystoneAuth` with password and
  application-credential flows, `X-Subject-Token` capture, token caching with a
  60-second refresh margin and service catalog exposure.
- **Nova and Cinder** generated paths omit `/v2.1/{project_id}` and
  `/v3/{project_id}`. Their `Client` inserts the token project ID (or
  `SessionConfig.project_id`) into the base URL.
- **Swift** resolves the service root because the catalog endpoint includes the
  account and generated operations accept `{account}` explicitly.
- **Manila** uses the versioned/project-scoped catalog endpoint unchanged
  because generated paths are relative to it.

Every service repo exposes its generated modules publicly as the complete raw
surface in addition to the `Client` configuration helper. Generated code is
never edited by hand.

## Planned application

### `console`

- **URL:** <https://github.com/tikloud/console>
- **Status:** design documentation only; no code, Cargo files or CI yet.
- **Role:** planned Horizon-style OpenStack web console using Tokio, Axum,
  Topcoat and Toasty.

The console's canonical documentation is maintained in that repository. See
[`console.md`](console.md) for a summary and links.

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

console (planned) ──► selected clients + openstack-core
```

Rules:

- Service crates depend on `openstack-core` by its release tag; they do not
  vendor a copy of core.
- Other services do not depend on the generated contents of the Keystone crate.
  Applications that want Keystone login add `openstack-keystone` and pass its
  `KeystoneAuth` as an `openstack_core::TokenProvider`.
- Each service repo has its own release tag derived from its upstream OpenStack
  service version.
- Spec updates and core dependency bumps are proposed as separate tested pull
  requests.

## Standard service repository layout

```text
openstack-<service>-rs/
├── Cargo.toml                  # Hand-owned version, metadata and dependencies
├── Cargo.lock
├── README.md                   # Service-specific usage and endpoint notes
├── LICENSE
├── spec/
│   ├── openapi.yaml            # Vendored upstream snapshot
│   └── upstream.json           # Provenance and OpenStack release/version mapping
├── src/
│   ├── lib.rs                  # Hand-written exports and module declarations
│   ├── client.rs               # Session → generated Configuration facade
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

The exact file list varies slightly: Keystone adds `src/auth.rs` and auth tests;
Glance, Swift and Barbican include streaming/upload dependencies; binary
payload support may add generated helpers under `src/apis`.
