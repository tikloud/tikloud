# Tikloud documentation

This directory is the entry point for organization-wide documentation. It
explains how the Tikloud repositories fit together, how releases and automation
work and where service- or product-specific details live.

## Reading paths

| If you want to… | Read |
|---|---|
| Understand what exists and where | [`repositories.md`](repositories.md) |
| Understand the client architecture and auth model | [`architecture.md`](architecture.md) |
| Know which OpenStack services and versions are supported | [`openstack-support.md`](openstack-support.md) |
| Make or verify a release | [`versioning.md`](versioning.md) |
| Build, regenerate or add a client | [`development.md`](development.md) |
| Understand CI, bots and branch protection | [`automation.md`](automation.md) |
| Work on the planned web console | [`console.md`](console.md) and the [console repository](https://github.com/tikloud/console) |
| Review security practices | [`security.md`](security.md) |
| See what comes next | [`roadmap.md`](roadmap.md) |

## Source-of-truth boundaries

- **Organization documentation** lives in this repository (`tikloud/tikloud`).
- **Service-specific usage, endpoint notes and generated code** live in each
  `openstack-*-rs` repository.
- **Client generation tooling and shared crates** live in
  `tikloud/openstack-rust`.
- **Console design documentation** lives in `tikloud/console`. This repository
  only summarizes the console and links to it.

When organization behavior and a service README disagree, treat the more
specific repository as authoritative for its service and update the
organization document to remove the conflict.

## Document status labels

Documents use these terms deliberately:

- **Implemented** — present on the default branch and verified by CI.
- **Planned** — agreed design not yet implemented.
- **Design only** — documentation exists without executable code.
- **Deferred** — intentionally outside the current scope.

## Conventions

- Links to repositories use full `https://github.com/tikloud/...` URLs when they
  cross repository boundaries.
- Commands assume a POSIX shell and stable Rust unless stated otherwise.
- Dates and release versions are written explicitly; avoid relative wording such
  as "current" without a date.
- Update this index when adding or renaming a document.

## Related repositories

- [Console documentation](https://github.com/tikloud/console#documentation)
- [Shared client foundation](https://github.com/tikloud/openstack-rust#readme)
- [Keystone client](https://github.com/tikloud/openstack-keystone-rs#readme)
