# Security policy

## Reporting a vulnerability

Do not open a public issue for a suspected security vulnerability.

Use GitHub's private vulnerability reporting on the affected repository if
enabled, or contact the maintainers privately through the `tikloud`
organization. Include:

- the affected repository and version/tag or commit;
- configuration or deployment details relevant to the issue;
- reproduction steps or a proof of concept;
- potential impact, especially whether credentials, tokens or cross-project
  data could be exposed.

Do not include real OpenStack credentials, tokens or production data in
reports. Use synthetic values where possible.

## Scope

This repository contains organization-level documentation. Security issues may
belong to:

- the shared foundation or tooling in
  [`tikloud/openstack-rust`](https://github.com/tikloud/openstack-rust);
- a generated service client in `tikloud/openstack-*-rs`;
- the planned console application and its design in
  [`tikloud/console`](https://github.com/tikloud/console).

See [`docs/security.md`](docs/security.md) for the organization's security
practices and the console repository's security documentation for the planned
application threat model.

## Supported versions

Security fixes are applied to the latest released version of each repository.
Older tags may not receive fixes; consumers should plan to move to the latest
release for the supported OpenStack series.
