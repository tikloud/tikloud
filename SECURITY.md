# Security policy

## Reporting a vulnerability

Do not open a public issue for a suspected security vulnerability in Ti Kloud.

Use GitHub's private vulnerability reporting on the affected repository if
enabled, or contact the Ti Kloud maintainers privately through the `tikloud`
organization. Include:

- the affected Ti Kloud repository, product surface or client version/tag/commit;
- relevant environment details (Console, control plane, OpenStack foundation,
  landing page);
- reproduction steps or proof of concept;
- potential impact, especially exposure of credentials, tokens, customer data or
  cross-organization/cross-project access.

Do not include real customer data, passwords, OpenStack credentials or
production tokens in reports. Use synthetic values where possible.

## Scope

Ti Kloud is pre-launch. Security-sensitive areas include:

- **Customer product (planned):** `console.tikloud.org`, Ti Kloud accounts and
  sessions, organization/project authorization, control-plane/service
  credentials, provisioning operations and billing when added.
- **Platform foundation (implemented):** Rust OpenStack clients,
  `openstack-core`, spec normalization/generation tooling and release
  automation in `tikloud/openstack-*`.
- **Public surfaces:** landing page at `tikloud.org` once implemented, and
  documentation/deployment configuration.

See [`docs/security-compliance.md`](docs/security-compliance.md) for product
security goals and compliance status, and [`docs/security.md`](docs/security.md)
for client foundation practices. The Console repository holds the detailed
Console threat model.

## Supported versions

- **Client foundation:** security fixes apply to the latest released version of
  each repository; older tags may not receive fixes.
- **Console / landing page:** no executable releases exist yet. Once released,
  fixes apply to the deployed production version and `main`.

## No bug bounty

No bug bounty program is currently announced. Good-faith reports are welcome and
will be acknowledged as capacity allows.
