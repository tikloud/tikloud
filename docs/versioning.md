# Versioning and releases

## Principles

Ti Kloud product surfaces, the Console and the OpenStack client foundation use
independent version schemes. The service clients are internal platform
building blocks and are not all released under one version: each mirrors the
version of the corresponding upstream OpenStack service in the targeted
OpenStack release.

| Artifact | Version scheme | Current |
|---|---|---|
| Service client `openstack-<service>` | Upstream OpenStack service version | 14 distinct versions in 2026.2; see [`repositories.md`](repositories.md) |
| `openstack-core` / `tikloud/openstack-rust` | `<OpenStack year>.<series>.<core revision>` | `2026.2.0` |
| Git tag / GitHub Release (foundation) | `v` + package version | e.g. `v34.1.0`, `v2026.2.0` |
| `tikloud/console` | Independent application SemVer; planned first release `0.1.0` | Design phase |
| `tikloud/landing-page` | Independent version or deploy-based release | Design phase |
| Ti Kloud product/API version | To be defined with the control plane; independent of client crate versions | Open decision |

The version numbers in this document do **not** describe the availability of
the Ti Kloud managed service. The product is pre-launch regardless of client
release tags.

OpenStack 2026.2 (Hibiscus) maps to:

| Service | Version |
|---|---|
| Keystone | `30.0.0` |
| Glance | `33.0.0` |
| Nova | `34.1.0` |
| Placement | `16.0.0` |
| Neutron | `29.0.0` |
| Cinder | `29.3.0` |
| Swift | `2.38.3` |
| Ironic | `39.1.0` |
| Octavia | `19.0.0` |
| Designate | `23.0.0` |
| Manila | `23.0.2` |
| Barbican | `23.0.0` |
| Magnum | `23.0.0` |
| Cyborg | `17.0.1` |

The mapping is stored in
[`tooling/openstack-release.json`](https://github.com/tikloud/openstack-rust/blob/main/tooling/openstack-release.json).

## Cargo versions and dependency tags

Cargo versions and Git tags use the service version directly:

```toml
[package]
name = "openstack-nova"
version = "34.1.0"

[package.metadata.openstack]
release = "2026.2"
upstream_version = "34.1.0"

[dependencies]
openstack-core = { git = "https://github.com/tikloud/openstack-rust", tag = "v2026.2.0" }
```

Consumers pin the service tag they use:

```toml
openstack-nova = { git = "https://github.com/tikloud/openstack-nova-rs", tag = "v34.1.0" }
openstack-core = { git = "https://github.com/tikloud/openstack-rust", tag = "v2026.2.0" }
```

Each `spec/upstream.json` also records:

- `openstack_release`: `2026.2`
- `openstack_service_version`: the service version, e.g. `34.1.0`

## Client-only revisions

When the console (or a service facade) needs a fix but OpenStack has not
published a new service version, the client release uses Cargo build metadata:

```text
Version: 34.1.0+client.1
Tag:     v34.1.0+client.1
```

Rules:

- The base `34.1.0` must equal `package.metadata.openstack.upstream_version`.
- `+client.N` increments for each client-only revision on the same upstream
  service version.
- Git tags are distinct even though Cargo ignores build metadata for precedence;
  consumers pin the tag or a full revision.
- When the upstream service releases `34.2.0` or a later 2026.2 patch, the next
  normal client version is that service version without the `+client` suffix.
- Release notes state why the revision exists and which client code changed.

## Release validation

The reusable `service-release.yml` workflow requires a `version` input and
checks, in order:

1. the version matches `^\d+\.\d+\.\d+(?:\+client\.\d+)?$`;
2. Cargo `package.version` equals the input version;
3. `package.metadata.openstack.release` and `upstream_version` exist;
4. `spec/upstream.json` has the same release and service version;
5. the base version (before any `+`) equals `upstream_version`;
6. `cargo fmt`, Clippy and tests pass;
7. a GitHub Release for tag `v<version>` does not already exist.

Only then does it create the tag and GitHub Release at the triggering commit.
The support repository has its own release workflow validating
`2026.2.0`-style versions against `tooling/openstack-release.json`.

## Releasing a service

Run from the service repository's default branch after CI is green:

```sh
gh workflow run release.yml -f version=34.1.0
```

The workflow creates `v34.1.0` and a GitHub Release at the current default
branch commit.

For a client-only revision:

```sh
gh workflow run release.yml -f version=34.1.0+client.1
```

Releasing the support core:

```sh
gh workflow run release.yml --repo tikloud/openstack-rust -f version=2026.2.0
```

### Ordering when core changes

1. Merge and release `tikloud/openstack-rust` first.
2. Each service's weekly `core-update` workflow (or a manual run) bumps the
   `openstack-core` dependency tag, refreshes the lockfile, runs checks and opens
   a pull request.
3. Merge each green PR through normal branch protection.
4. Release service clients only when their code or pinned core requires a new
   service version/revision.

A core release does not automatically change service versions. If the merged
core bump should be published for a service without a new upstream OpenStack
service version, release it as a client revision, for example
`34.1.0+client.1`; the tag still points at a commit whose `openstack-core` tag
is the newer core release.

## Releasing when a new OpenStack series arrives

1. Update `tooling/openstack-release.json` in `openstack-rust` with the new
   series, codename, core version and each service's upstream version.
2. Audit or refresh each spec snapshot as described in
   [`openstack-support.md`](openstack-support.md).
3. Bump each service's Cargo version, metadata and spec provenance; update
   READMEs, templates and docs.
4. Release `openstack-core` first, then services in dependency order.
5. Update the tables in this repository and each repository's release notes.

## Immutability and history

- Published tags and releases are not moved or reused. A bad release is
  superseded by a new version (`+client.N` or upstream service patch), not by
  force-pushing a tag.
- The earlier placeholder `v0.1.0` releases and the temporary unified
  `v2026.2.0` service releases were removed during initial setup. The current
  releases are the service-versioned tags listed in
  [`repositories.md`](repositories.md).
- Proposed release notes and version bumps are reviewed through normal pull
  requests; the release workflow runs after merge.

## Console and landing page versioning (planned)

- **Console (`console.tikloud.org`)** will use independent semantic versions
  starting at `0.1.0` for the first executable release. Its release notes must
  list the supported control-plane API version and any client/OpenStack
  foundation compatibility; Console versions are not OpenStack service
  versions.
- **Landing page (`tikloud.org`)** is a content site. It can use tag-based
  semantic versions or deploy-based releases once implementation is chosen.
  Every published change should pass the bilingual content/claims checklist in
  the landing-page repository.
- Neither product repository is included in the client release train, and
  updating a client crate does not automatically release either product.
- Public/control-plane API versioning will be defined with the control plane;
  aiming for `/api/v1`-style additive evolution and explicit deprecation is
  expected but not yet implemented.

## Workspace vs repository tags

There is no single monorepo release encompassing all clients. Each repository
has its own tag and GitHub Release, so a consumer can upgrade Nova without
upgrading Neutron. `openstack-core` is the only shared dependency and is pinned
separately.
