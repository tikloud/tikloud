# Organization architecture

## Layers

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Applications                                                         │
│ tikloud/console (planned): Tokio + Axum + Topcoat + Toasty            │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ calls typed Rust clients
┌───────────────────────────────▼──────────────────────────────────────┐
│ Service clients (14 repositories)                                    │
│ generated APIs/models + hand-written Client facade                   │
│ keystone auth + nova/glance/neutron/cinder/... clients               │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ depends on tag v2026.2.0
┌───────────────────────────────▼──────────────────────────────────────┐
│ openstack-core (tikloud/openstack-rust)                              │
│ Session · TokenProvider · AccessToken · catalog · endpoint resolution │
│ ApiError parsing · HTTP client with X-Auth-Token                      │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ HTTPS
┌───────────────────────────────▼──────────────────────────────────────┐
│ OpenStack services                                                    │
│ Keystone / Nova / Glance / Neutron / Cinder / ...                     │
└──────────────────────────────────────────────────────────────────────┘
```

## Shared foundation: `openstack-core`

`openstack-core` deliberately knows nothing about individual OpenStack APIs.

- **`TokenProvider`** supplies an `AccessToken` asynchronously.
  Implementations cache and refresh tokens.
- **`AccessToken`** wraps the token in a secret container, records expiry,
  issued time, project ID and the Keystone service catalog, and redacts the
  value from `Debug`.
- **`Session`** combines a provider, HTTP settings and endpoint overrides. It
  resolves catalog endpoints by service type, interface and region.
- **Endpoint helpers** remove duplicate version segments and handle
  project-scoped base URLs.
- **`ApiError`** parses common OpenStack error envelopes while retaining status,
  title, message, code and request ID.

`Session::http_client_with_token` adds `X-Auth-Token` as a default header on a
reqwest client. This avoids using the generated `api_key` field, which would
send the token under unrelated headers because OpenAPI Generator cannot
represent multiple Keystone `apiKey` security schemes correctly.

## Service clients

Each service client is split into two parts.

### Generated part

`src/apis` and `src/models` are produced from a pinned OpenAPI specification by
OpenAPI Generator's `rust` target. The generator uses:

- `reqwest` with rustls TLS;
- `serde` models;
- single-request parameter structs;
- an enum-name suffix (`Value`) to avoid collisions such as an enum named
  `Default`;
- no generation timestamp.

Generated modules compile with warnings and Clippy suppressed at the module
boundary. They are replaced by CI regeneration and must not be hand-edited.

### Hand-written part

`src/lib.rs` exposes generated modules and a `Client` facade. The facade:

- resolves the service base URL (service-specific behavior when needed);
- fetches the current token and creates an authenticated HTTP client;
- sets the user agent;
- constructs an OpenAPI Generator `Configuration`.

Users call generated operations with that configuration. Keystone additionally
provides an auth provider in `src/auth.rs`; other services rely only on
`openstack-core`.

## Authentication and tokens

### Login

`openstack-keystone::auth::KeystoneAuth` supports:

- password authentication with user name or ID, optional user domain and
  project/domain scope;
- application-credential authentication;
- auth URLs with or without a trailing `/v3`;
- token caching with a 60-second refresh margin;
- single-flight authentication through a Tokio mutex;
- invalidation of a rejected cached token.

Keystone returns the token in `X-Subject-Token`, not the response body. The
generated Keystone operation returns only the body, so `KeystoneAuth`
performs the auth request directly to capture and parse that header.

### Service calls

A service client depends on `openstack_core::TokenProvider`, not on Keystone.
Applications can:

1. use `KeystoneAuth` as the provider for a `Session`, or
2. use `StaticTokenProvider` with an externally obtained token and an endpoint
   override.

`Session` selects a catalog endpoint by service type, interface (public,
internal, admin) and optional region. A session endpoint override bypasses
catalog lookup.

### Project-scoped APIs

Nova and Cinder APIs put the project ID in paths such as
`/v2.1/{project_id}/servers` and `/v3/{project_id}/volumes`. The upstream specs
omit that segment. The build normalizes those specs by stripping the leading
version prefix, and the client facade builds the base URL as:

```text
<service root>/<version>/<project_id>
```

The project ID comes from the token or `SessionConfig.project_id`. A
project-scoped token is required unless the session explicitly supplies one.

### Catalog endpoint quirks

| Service | Endpoint behavior |
|---|---|
| Keystone | Catalog may include `/v3`; generated paths include `/v3`, so a matching trailing version is removed |
| Glance, Neutron, Ironic, Octavia, Designate, Barbican, Magnum, Cyborg | Resolve endpoint and remove trailing version only when generated paths already include it |
| Placement | Paths are version-relative; endpoint URL is used as-is |
| Manila | Catalog endpoint already carries the version/project scope; paths are relative to it |
| Swift | Catalog endpoint includes the account; base is resolved to the service root and generated operations receive `{account}` |
| Nova, Cinder | Project ID inserted into base URL; version prefixes removed from generated paths |

## Generation pipeline

```text
gtema/openstack generated spec snapshot (pinned commit)
        │
        ▼
spec/openapi.yaml  +  spec/upstream.json (provenance, release versions)
        │
        ▼  normalize_spec.py (deterministic)
JSON used as generator input (not committed)
        │
        ▼  openapi-generator 7.28.0 (rust target)
temporary generated output
        │
        ▼  copy only src/apis and src/models; rustfmt
service repository
        │
        ▼  cargo fmt --check / clippy / test / doc, git diff check
CI
```

### Why normalization exists

OpenStack's code-generated specs use OpenAPI 3.1 JSON Schema constructs that
OpenAPI Generator's Rust target cannot compile:

- type arrays such as `["string", "null"]` or `["integer", "string"]`;
- unsupported `anyOf`/`allOf` and unions whose Rust variants collide;
- microversion/action trees encoded as large `oneOf` unions;
- occasional missing response declarations.

The normalizer:

- chooses a concrete type for type arrays and records nullability;
- merges object unions into one object with merged optional properties;
- collapses scalar unions to a usable scalar type;
- handles `allOf` as a merged object;
- removes `additionalProperties` from non-object schemas;
- removes unsupported `mutualTLS` security schemes and dangling security
  references;
- flattens union constructs recursively, including in parameters.

Every operation and field is retained, but discriminated union typing is lost:
a field that is one of several schemas upstream becomes a merged model. This is
a documented trade-off of using OpenAPI Generator's Rust target, not a silent
spec change.

### Reproducibility

- The generator version and JAR SHA-256 are pinned in `openstack-rust`.
- The spec snapshot is committed with its source URL commit and SHA-256.
- Generated code is committed; CI regenerates it and fails on any diff.
- `hideGenerationTimestamp=true` and rustfmt make output deterministic.
- Generator downloads come from the official GitHub release, are cached per
  repository and verified by checksum.

## Error model

Every client exposes OpenAPI Generator operation errors and the console-level
core error for auth, session, endpoint and HTTP setup. `openstack_core::ApiError`
preserves:

- HTTP status;
- OpenStack error title and message;
- error code when present;
- `X-OpenStack-Request-Id` when the caller captured it.

Authentication errors in `KeystoneAuth` parse the response body and request ID
into `Error::Api`; missing `X-Subject-Token` becomes `Error::Protocol`. Tokens
and passwords are redacted from `Debug` output.

## Applications

The planned `tikloud/console` application uses the clients inside a separate
process built on Tokio, Axum, Topcoat and Toasty. It keeps tokens server-side,
persists sessions and a refreshable inventory cache, and submits actions
through the same typed clients. Its design is documented in
[tikloud/console](https://github.com/tikloud/console#documentation) and
summarized in [`console.md`](console.md).

## Architectural boundaries

1. **Generated code is replaceable.** Hand-written facades and tooling own
   behavior; generated files only map the spec.
2. **Core knows no service.** Service-specific URL and auth rules stay in
   client crates.
3. **Service clients do not know about each other.** An application composes
   Keystone auth and service clients via `openstack-core`.
4. **Applications do not copy generated clients.** They depend on released
   tags.
5. **OpenStack stays authoritative.** Caches in applications never authorize
   actions or replace OpenStack policy.
