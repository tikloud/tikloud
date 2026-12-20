# Platform foundation security practices

## Reporting

Do not report vulnerabilities in public issues. Follow [`SECURITY.md`](../SECURITY.md).
Use GitHub private vulnerability reporting where enabled or contact the
maintainers privately through the `tikloud` organization.

## Scope

This document covers the Rust client foundation, generator tooling and
repository settings used to build the Ti Kloud platform. Product-level security
and compliance are in [`security-compliance.md`](security-compliance.md); the
Console's threat model is in
[tikloud/console authentication and security](https://github.com/tikloud/console/blob/main/docs/authentication-security.md).

The OpenStack clients are infrastructure building blocks. Customer-facing Ti
Kloud services must not expose Keystone credentials or raw OpenStack tokens;
those controls are owned by the Console and control plane.

## Credential and token handling in clients

- **Keystone auth** captures tokens from `X-Subject-Token`. Tokens and
  passwords are wrapped in `secrecy::SecretString`; `Debug` implementations
  redact them.
- **Generated and core debug output** must not include `X-Auth-Token` values.
  Tests use synthetic tokens and canary checks.
- **Token caching** is in memory, with a 60-second refresh margin and a
  serialized refresh mutex in `KeystoneAuth`.
- **Invalidation** drops a rejected token on explicit request; clients do not
  blind-retry mutating OpenStack requests after a 401.
- **TLS** uses rustls through reqwest; certificate verification is not disabled
  by client code.
- **Logging** should never include request bodies for Keystone authentication,
  auth headers or bearer tokens. The libraries do not log credentials.
- **Error parsing** includes OpenStack error messages and request IDs, which are
  safe for diagnostics; response bodies are not echoed wholesale.

Applications are responsible for safe storage of credentials they use to create
a `KeystoneAuth`, restricting who can configure auth URLs and protecting
process memory/logs. The planned console addresses this with a server-side
encrypted vault and opaque sessions.

## Supply chain

### OpenAPI Generator

- Version pinned to a specific release in `tooling/install_generator.sh`.
- Downloaded from the official OpenAPITools GitHub release (fallback Maven
  coordinates documented in history), not from an unpinned "latest" URL.
- Verified with SHA-256 before execution; mismatches abort the job.
- Cached per repository under a checksum-derived actions cache key.

### Update tooling

- Toolkit reusable workflows are pinned by full commit SHA.
- GitHub Actions dependencies are pinned by version tags and updated through
  Dependabot; the organization should restrict allowed actions to reviewed
  sources.
- Python toolkit dependencies are pinned in `tooling/requirements.txt`.
- Cargo dependencies are locked in each repository's `Cargo.lock` and installed
  with `--locked` in CI.

### Pull request isolation

- CI workflows run with `contents: read` by default.
- Spec-update/core-update jobs are the only jobs granted
  `contents: write`/`pull-requests: write`, and only on the default branch's
  scheduled/manual runs.
- No OpenStack credentials, cloud tokens or production secrets are stored in
  GitHub Actions.
- Fork PRs do not receive repository secrets.
- The release workflow validates versions and runs tests before creating a
  tag/release with `GITHUB_TOKEN`.

## Repository settings

Enabled on client repositories and the toolkit:

- Dependabot alerts and automated security fixes;
- secret scanning and push protection for public repositories;
- branch protection on `main` with pull requests, required CI checks,
  conversation resolution and no force pushes/deletions.

Repository administrators can bypass settings in an emergency; such actions
should be documented and followed by re-enabling protection.

## Secrets in development

- Use disposable OpenStack credentials or mocks for development.
- Never commit `.env` files, cloud auth configs, encryption keys or captured
  tokens.
- If a token is accidentally committed, revoke it in Keystone and purge it from
  git history; deleting the file in a later commit is not sufficient.
- Test fixtures must use clearly synthetic identifiers and secrets.

## Dependency and vulnerability response

1. Triage Dependabot alerts and CI advisories.
2. Patch or upgrade the affected crate; prefer patch/minor unless a major
   upgrade is required.
3. Regenerate clients when a generator/tool dependency changes.
4. Run CI (including all generated crates) and release patched versions:
   - service client-only fix → `+client.N` revision;
   - upstream OpenStack change → next upstream service version;
   - `openstack-core` change → new core release then core-update PRs.
5. Document security-relevant changes in release notes without revealing
   exploit details before users can update.

## Console and control-plane security (planned)

The Console documentation covers:

- Ti Kloud account sign-up/login, email verification, password reset and secure
  server-side sessions (customers do not log in with Keystone);
- CSRF/Origin protections, secure cookie attributes and rate limiting;
- organization/project role enforcement and cross-tenant isolation tests;
- encrypted service credentials held only by the control plane, never sent to
  browsers;
- request ID and redacted audit logging without passwords/tokens;
- secret canary tests and opt-in-only live tests.

No Console or control-plane code exists yet, so none of those controls should be
assumed present until implemented and tested. Full product security/compliance
goals are in [`security-compliance.md`](security-compliance.md); the Console
threat model is in `tikloud/console`.
