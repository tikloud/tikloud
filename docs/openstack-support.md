# OpenStack foundation support

## Role in Ti Kloud

Ti Kloud is a managed PaaS provider; OpenStack is the infrastructure substrate
behind the Ti Kloud control plane. The 14 Rust clients documented here are the
platform foundation used to talk to OpenStack—not the customer-facing Ti Kloud
API. Customers manage organizations, projects and PaaS resources through the
Console; they do not receive OpenStack credentials.

## Target release

The Ti Kloud OpenStack client foundation targets **OpenStack 2026.2
(Hibiscus)**.

Coverage is defined by the services that:

1. appear in the OpenStack components catalog selected for the foundation, and
2. have a machine-readable OpenAPI specification produced from the service
   source by OpenStack's `openstack-codegenerator` project.

## Covered services

| OpenStack project | Client repository | Crate | Upstream service version in 2026.2 | API micro/version | Spec snapshot path |
|---|---|---|---|---|---|
| Keystone | `openstack-keystone-rs` | `openstack-keystone` | `30.0.0` | `3.14` | `openstack_types/data/identity/v3.14.yaml` |
| Glance | `openstack-glance-rs` | `openstack-glance` | `33.0.0` | `2.18` | `openstack_types/data/image/v2.18.yaml` |
| Nova | `openstack-nova-rs` | `openstack-nova` | `34.1.0` | `2.104` | `openstack_types/data/compute/v2.104.yaml` |
| Placement | `openstack-placement-rs` | `openstack-placement` | `16.0.0` | `1.39` | `openstack_types/data/placement/v1.39.yaml` |
| Neutron | `openstack-neutron-rs` | `openstack-neutron` | `29.0.0` | `2.30` | `openstack_types/data/network/v2.30.yaml` |
| Cinder | `openstack-cinder-rs` | `openstack-cinder` | `29.3.0` | `3.71` | `openstack_types/data/block-storage/v3.71.yaml` |
| Swift | `openstack-swift-rs` | `openstack-swift` | `2.38.3` | `1.0` | `openstack_types/data/object-store/v1.yaml` |
| Ironic | `openstack-ironic-rs` | `openstack-ironic` | `39.1.0` | `1.115` | `openstack_types/data/baremetal/v1.115.yaml` |
| Octavia | `openstack-octavia-rs` | `openstack-octavia` | `19.0.0` | `2.27` | `openstack_types/data/load-balancer/v2.27.yaml` |
| Designate | `openstack-designate-rs` | `openstack-designate` | `23.0.0` | `2.1` | `openstack_types/data/dns/v2.1.yaml` |
| Manila | `openstack-manila-rs` | `openstack-manila` | `23.0.2` | `2.99` | `openstack_types/data/shared-file-system/v2.99.yaml` |
| Barbican | `openstack-barbican-rs` | `openstack-barbican` | `23.0.0` | `1.3` | `openstack_types/data/key-manager/v1.3.yaml` |
| Magnum | `openstack-magnum-rs` | `openstack-magnum` | `23.0.0` | `1.15` | `openstack_types/data/container-infrastructure-management/v1.15.yaml` |
| Cyborg | `openstack-cyborg-rs` | `openstack-cyborg` | `17.0.1` | `2.3` | `openstack_types/data/accelerator/v2.3.yaml` |

The API version column is the `info.version` of the pinned OpenAPI document and
represents the maximum/current API version the snapshot describes. Individual
operations may carry narrower `x-openstack` microversion metadata in the source
spec; microversion-discriminated variants are flattened during generation (see
[`architecture.md`](architecture.md#why-normalization-exists)).

## Service version mapping

`tooling/openstack-release.json` in `tikloud/openstack-rust` records the
mapping used for release validation:

```json
{
  "series": "2026.2",
  "codename": "Hibiscus",
  "core_version": "2026.2.0",
  "services": {
    "keystone": "30.0.0",
    "glance": "33.0.0",
    "nova": "34.1.0",
    "placement": "16.0.0",
    "neutron": "29.0.0",
    "cinder": "29.3.0",
    "swift": "2.38.3",
    "ironic": "39.1.0",
    "octavia": "19.0.0",
    "designate": "23.0.0",
    "manila": "23.0.2",
    "barbican": "23.0.0",
    "magnum": "23.0.0",
    "cyborg": "17.0.1"
  }
}
```

Service versions were taken from the OpenStack 2026.2 Hibiscus release page
(<https://releases.openstack.org/hibiscus/>). When a service publishes a newer
patch in the 2026.2 series, update the mapping and release the client with that
service version. See [`versioning.md`](versioning.md).

## Specification provenance

The vendored snapshots come from the `gtema/openstack` repository's generated
OpenAPI data, which is produced by OpenStack's `openstack-codegenerator`:

- **Source repository:** `gtema/openstack`
- **Pinned commit for this alignment:** `15e60c49810754575cabf5f7023b4df164f459c0`
- **Data root:** `openstack_types/data/`
- **Per-service file path:** recorded in each service's `spec/upstream.json`

Each `spec/upstream.json` records:

- source repository, ref and commit;
- source directory/path and whether it is versioned;
- SHA-256 of the vendored file;
- OpenAPI `spec_version` and `title`;
- the targeted OpenStack release (`openstack_release`);
- the upstream OpenStack service version (`openstack_service_version`).

### Caveats

- OpenStack does not publish a single official per-release downloadable bundle
  of all these OpenAPI documents. The snapshots are therefore pinned
  third-party mirrors of the code generator output, not an OpenStack release
  artifact.
- The `2026.2` service versions are the upstream service release versions for
  Hibiscus. The spec snapshots were not regenerated from an official `2026.2`
  tag for this documentation-only alignment; they should be audited against
  2026.2 service behavior before claiming exhaustive 2026.2 conformance.
- Swift is a static hand-maintained upstream spec rather than an inspected
  runtime API, so it is the least complete generated surface and is expected to
  need a larger hand-written facade.
- The generated clients are tested against mock HTTP servers and compile-time
  generation checks. There is no committed matrix of live-cloud conformance
  runs; live tests are planned as opt-in workflows per service.

## Not covered by the initial 14 clients

### Dashboards without service APIs

- **Horizon** — web dashboard, not a service API. Its functionality is the
  subject of the planned [`tikloud/console`](https://github.com/tikloud/console)
  project.
- **Skyline** — next-generation dashboard, likewise not a service API.

### API services without an upstream OpenAPI spec at selection time

The following components appeared on the OpenStack components page but did not
have an `openstack-codegenerator` OpenAPI spec in the selected upstream data:

- Zun
- Storlets
- Heat
- Mistral
- Zaqar
- Blazar
- Aodh
- Trove
- Freezer
- Masakari

They are out of scope until a maintained, reviewable OpenAPI specification is
available. Hand-authoring specs is a separate spec-maintenance project.

### Other OpenStack projects

Watcher has an upstream spec in the code generator data but was not among the
components selected for the initial client set. Projects listed elsewhere in
OpenStack API references (for example Ceilometer, Gnocchi, CloudKitty, Sahara,
Senlin or Vitrage) are also outside the current scope. Adding a service requires
a client repository, service metadata in the toolkit, a pinned spec, generation
support and CI—not just a generated crate.

## Platform compatibility

- **Language:** stable Rust; no minimum Rust version is currently declared in
  the client crates. CI uses the current stable toolchain.
- **TLS:** clients configure reqwest with rustls; OpenSSL is not required by the
  crates.
- **Operating systems:** generated code and dependencies are platform-neutral;
  CI runs on Ubuntu Linux.
- **Async runtime:** clients expose async operations that run on Tokio or any
  executor compatible with reqwest/hyper; applications typically use Tokio.

## Coverage growth checklist

To add a service:

1. Confirm its spec exists and compiles through `normalize_spec.py` and the
   pinned OpenAPI Generator.
2. Add an entry to `tooling/services.json` (crate, service type, base URL mode,
   upstream path).
3. Add the service version to `tooling/openstack-release.json`.
4. Scaffold the repository and commit the generated output and `Cargo.lock`.
5. Add service-specific tests and hand-written facade behavior where generated
   code is insufficient.
6. Create the GitHub repository, enable security settings and branch protection
   and complete a CI run.
7. Release using the upstream service version and update this document and
   [`repositories.md`](repositories.md).
