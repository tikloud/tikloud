# Development guide

This guide covers engineering of the **Rust OpenStack client foundation** used
by Ti Kloud's future control plane. The Console and landing page are separate
product repositories with their own design/development documentation; they will
gain code, build files and CI only after their compatibility spikes and scopes
are approved.

Ti Kloud is a managed PaaS provider. When working on the client foundation,
remember that customers do not use these crates directly: the control plane is
the expected consumer, and customer-facing features must go through Ti Kloud
organizations, projects and service boundaries.

## Prerequisites

For working on the generated clients and tooling:

- **Rust** stable with `rustfmt` and `clippy`
- **Python 3.12+** with the toolkit requirements (`PyYAML`)
- **Java 21** for OpenAPI Generator CLI
- OpenAPI Generator CLI **7.28.0** (exact version pinned by the toolkit)
- `git`, `gh` (for workflow dispatch and GitHub API operations) and
  `curl`/`jq` for local inspection
- Optional: `openapi-generator` installed locally (for example through
  Homebrew); CI downloads the pinned JAR from the official GitHub release and
  verifies its SHA-256

No OpenStack deployment is required for unit tests, generation checks or mock
HTTP tests.

## Repositories to clone

Most changes involve one service plus the toolkit:

```sh
git clone https://github.com/tikloud/openstack-rust.git
git clone https://github.com/tikloud/openstack-nova-rs.git
```

The toolkit working tree is assumed to be at `../openstack-rust` relative to a
service repository.

## Toolkit setup

```sh
cd openstack-rust
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tooling/requirements.txt

# Core checks
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
```

The pinned generator JAR can be fetched and verified with:

```sh
JAR="$(bash tooling/install_generator.sh)"
java -jar "$JAR" version
```

`install_generator.sh` caches under `~/.cache/openapi-generator-cli`, verifies a
SHA-256 checksum and retries transient download failures.

## Service repository checks

```sh
cd ../openstack-nova-rs
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked --all-targets
cargo doc --locked --no-deps
```

Tests are mock-server/unit tests; they do not require network access to an
OpenStack cloud. Constructing `Client` with a `StaticTokenProvider` and endpoint
override lets tests exercise configuration and request behavior offline.

## Regenerating a service client

Generated files are owned by the generator. Never hand-edit `src/apis` or
`src/models`; change the spec normalization, generator configuration or facade
instead.

Using a local `openapi-generator` command:

```sh
cd openstack-nova-rs
../openstack-rust/.venv/bin/python ../openstack-rust/tooling/generate_service.py \
  --service nova \
  --package openstack-nova \
  --repo-root . \
  --generator "openapi-generator"
```

Using the pinned JAR:

```sh
JAR="$(bash ../openstack-rust/tooling/install_generator.sh)"
../openstack-rust/.venv/bin/python ../openstack-rust/tooling/generate_service.py \
  --service nova \
  --package openstack-nova \
  --repo-root . \
  --generator "java -jar $JAR"
```

The script:

1. reads Cargo package metadata for the version;
2. loads `spec/openapi.yaml` and normalizes it in a temporary directory;
3. applies any service-specific path-prefix transforms from
   `tooling/services.json` (used by Nova and Cinder);
4. invokes OpenAPI Generator with the fixed Rust options;
5. replaces only `src/apis` and `src/models`;
6. runs `rustfmt` on the generated files.

After regeneration, `git diff` should contain only expected generated changes.
CI repeats generation and fails if committed files differ.

## Changing the normalization or generator options

1. Edit `tooling/normalize_spec.py` or `tooling/generate_service.py` in the
   toolkit.
2. Run the toolkit tests and regenerate at least one small service
   (for example Placement) and one large service (Nova or Neutron) locally.
3. Compile the results and inspect the generated diff for lost operations or
   unexpectedly changed public types.
4. Commit and push the toolkit change.
5. Update the reusable workflow pin SHA in each service repository that should
   pick up the change (see [Workflow pins](#workflow-pins)).
6. Run CI; a toolkit-only change does not automatically regenerate every service
   repository.

Important constraints in the normalizer:

- Do not alter operation paths/methods except the explicit `strip_path_prefix`
  rule for project-scoped APIs.
- Preserve all properties and operations; union flattening changes type shape,
  not field names.
- Keep the output deterministic. Avoid timestamps, unstable ordering or
  environment-dependent naming.
- Add tests or sample-spec checks when fixing a normalizer bug.

## Service-specific facade changes

Hand-written code belongs in:

- `src/lib.rs` — module declarations and public re-exports;
- `src/client.rs` — base URL and OpenAPI configuration construction;
- `src/auth.rs` (Keystone only) — authentication flows;
- tests and examples.

If a generated model name or operation signature is awkward for consumers, do
not patch generated code. Options:

- improve normalization or naming options in the toolkit;
- add a hand-written convenience method in `client.rs`/`auth.rs`;
- add a facade method in the underlying client repository rather than in an
  application.

## Adding a service

1. Confirm the upstream spec exists and compiles with the pinned generator.
2. Add the service entry to `tooling/services.json`.
3. Add the upstream version to `tooling/openstack-release.json` and the release
   tables in the organization docs and templates.
4. Create the GitHub repository (public, Apache-2.0, description/topics).
5. Scaffold from the toolkit:

   ```sh
   cd openstack-rust
   .venv/bin/python tooling/scaffold_service.py <service> \
     --output-root .. \
     --toolkit-sha "$(git rev-parse HEAD)" \
     --upstream-commit <gtema-commit> \
     --generator openapi-generator
   ```

6. Review generated output, add service-specific notes/tests as needed, run
   `cargo test`, commit and push.
7. Enable Dependabot alerts, automated security fixes, secret scanning, push
   protection and branch protection.
8. Watch CI, then release with the upstream service version.

The service is not considered supported until CI is green, the release exists
and the organization documentation tables are updated.

## Spec updates

`spec/openapi.yaml` is an upstream snapshot. The scheduled/manual spec-update
workflow:

1. resolves the latest versioned file in the configured upstream directory
   (or the fixed file for Swift);
2. downloads it at the upstream commit and updates `spec/upstream.json`;
3. regenerates the client and runs formatting, Clippy and tests;
4. pushes an `automation/spec-update-...` branch and opens a pull request.

It never auto-merges. If the generated diff introduces breaking API changes,
review the upstream API changes and decide whether the next release needs a new
upstream service version or a `+client.N` revision.

To run it manually:

```sh
gh workflow run spec-update.yml --repo tikloud/openstack-nova-rs
```

## Workflow pins

Service repositories call reusable workflows in `tikloud/openstack-rust` pinned
to a full commit SHA via:

```yaml
uses: tikloud/openstack-rust/.github/workflows/service-ci.yml@<sha>
with:
  toolkit-ref: <sha>
```

The `toolkit-ref` input tells the reusable workflow which toolkit commit to
check out. When a toolkit change must reach services:

1. push the toolkit commit;
2. replace the SHA in all service `.github/workflows/*.yml` files and release
   workflow `uses` references;
3. commit and push each service (or open PRs);
4. watch CI.

Release workflow input changes must be applied to every service's
`.github/workflows/release.yml` caller as well as the reusable workflow.

## Core updates

`tooling/update_core_ref.py` compares the `openstack-core` git tag in a service
`Cargo.toml` with the latest `openstack-rust` release. The `core-update`
workflow updates the tag, runs `cargo update -p openstack-core`, tests and opens
a pull request. Dependabot does not reliably update Git dependencies, which is
why this dedicated updater exists.

## Testing approach

- **Core:** unit tests for token redaction, catalog parsing, endpoint/version
  trimming, project ID helpers and API error parsing; mock-server auth tests in
  Keystone cover token capture, caching, application credentials, error parsing
  and generated-operation configuration.
- **Service clients:** compile-time verification of every generated file; a
  configuration test that builds an authenticated client, resolves the base URL
  and checks user-agent/API-key behavior.
- **CI:** regeneration drift, format, Clippy, tests and docs for every push/PR.
- **Live OpenStack:** not part of default CI. Treat any live conformance tests as
  opt-in and never put cloud credentials in pull-request workflows.

When adding tests that mock HTTP, use synthetic tokens and never print them.

## Documentation maintenance

- Global Ti Kloud docs live here (`tikloud/tikloud`).
- Service usage docs live in each service README.
- Console docs live in `tikloud/console`; landing-page docs live in
  `tikloud/landing-page`.
- Update the client tables in this repository after every release or version
  mapping change; product catalog/status/pricing claims are owned by the global
  product docs.
- Customer-facing product documentation is bilingual French/English; client
  foundation engineering docs are English-first. Keep the two roles distinct.
- Check relative Markdown links before committing.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `openapi-generator` not found | Install the CLI or use `java -jar "$JAR"` |
| CI `git diff` fails after regeneration | Generated files not committed, or local generator/toolkit version differs from the pinned SHA |
| Compile errors in generated models | Spec contains a construct the normalizer did not handle; reproduce locally with the JAR and update normalization |
| `cargo` cannot fetch `openstack-core` tag | Release/tag does not exist yet, or network cannot reach GitHub; confirm tag with `git ls-remote --tags` |
| Maven/GitHub download failure | Use the pinned GitHub release asset and retry; checksum mismatch means the cached file must be deleted |
| Workflow pin mismatch | Ensure both `@<sha>` and `toolkit-ref: <sha>` point to the same toolkit commit |
| Generated code has an enum/type collision | Check `enumNameSuffix=Value`; fix naming in normalization rather than editing generated files |
