# Client foundation automation

This document describes automation for the Rust OpenStack client foundation
used to build Ti Kloud's platform. Console and landing-page repositories will
define their own CI/deployment workflows when implementation starts; they are
not part of the client release train.

All foundation automation lives in each repository's `.github/` directory and
calls reusable workflows in `tikloud/openstack-rust` at a pinned commit SHA.
Service repositories do not duplicate workflow logic.

## Overview

| Workflow | Where | Trigger | Result |
|---|---|---|---|
| **CI** | Every repo | Push to `main`, pull requests | Regeneration drift check, fmt, Clippy, tests, docs |
| **Spec update** | Service repos | Weekly schedule and manual dispatch | Tested spec/regeneration PR |
| **Core update** | Service repos | Weekly schedule and manual dispatch | Tested `openstack-core` bump PR |
| **Release** | Every repo | Manual dispatch with version | Validated tag + GitHub Release |
| **Dependabot** | Every repo | Weekly | Grouped Cargo and Actions update PRs |
| **Dependabot security updates** | Every repo | Vulnerability alert | Targeted security PRs |

## CI

### Service repository CI

Caller (`ci.yml`):

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  ci:
    uses: tikloud/openstack-rust/.github/workflows/service-ci.yml@<toolkit-sha>
    with:
      toolkit-ref: <toolkit-sha>
      service: nova
```

The reusable workflow:

1. checks out the service repository and the toolkit at `toolkit-ref`;
2. installs Python dependencies, Java 21 and the pinned OpenAPI Generator;
3. caches the generator JAR and Rust build;
4. regenerates `src/apis` and `src/models` with
   `tooling/generate_service.py --service <service>`;
5. fails if `git diff --exit-code -- src/apis src/models` finds changes;
6. runs `cargo fmt --all -- --check`;
7. runs `cargo clippy --locked --all-targets -- -D warnings`;
8. runs `cargo test --locked --all-targets`;
9. runs `cargo doc --locked --no-deps`.

The support repository has its own CI with two jobs: `core` (Rust checks and
docs) and `tooling` (Python compilation, requirements and service-manifest
validation).

### Required checks

Branch protection on `main` requires:

- a pull request (zero required approvals so a maintainer can self-merge);
- strict status checks:
  - service repositories: `ci / ci`;
  - `openstack-rust`: `core` and `tooling`;
- conversation resolution;
- no force pushes or branch deletion.

The current protection does not enforce rules on administrators
(`enforce_admins=false`), allowing repository owners to recover from emergencies
or push initial setup commits. Team policy is to use pull requests normally,
avoid bypassing checks and review any exceptional direct push.

## Spec updates

Caller files live in each service repository and run weekly (Mondays) plus
`workflow_dispatch`:

```yaml
on:
  schedule:
    - cron: "17 4 * * 1"
  workflow_dispatch:
```

The reusable workflow:

1. resolves the newest versioned upstream file from `gtema/openstack` (or uses
   the fixed source for Swift) at the latest upstream commit;
2. downloads the candidate spec and compares its SHA-256 with the vendored
   file;
3. if unchanged, exits successfully without creating a branch;
4. if changed, updates `spec/openapi.yaml` and `spec/upstream.json`, regenerates
   the client and runs fmt, Clippy and tests;
5. pushes a branch named
   `automation/spec-update-<run-id>-<timestamp>`;
6. creates a pull request containing spec and generated-code changes.

The workflow never auto-merges and never pushes to `main`. The PR body records
that checks passed before the PR was opened.

### Bot PR checks

GitHub does not trigger pull-request workflows for PRs created with the
workflow's `GITHUB_TOKEN`. The automation workflow runs the same checks before
opening the PR. Because branch protection requires `ci / ci`, a maintainer may
need to close/reopen the PR or push an empty commit to produce the check run
before merging.

If the organization policy forbids Actions from creating PRs, the workflow
still pushes the tested branch, records a warning and writes a compare URL to
the job summary instead of failing. The current `tikloud` organization permits
Actions to create and approve pull requests, so automatic PR creation is
enabled. This was verified end to end with a temporary spec change; the test PR
and branch were removed.

## Core updates

Because Dependabot does not reliably update Git dependencies, each service has
a `core-update` workflow. It:

1. reads the latest release tag of `tikloud/openstack-rust` via the GitHub API;
2. compares it with the `openstack-core` tag in the service `Cargo.toml`;
3. if newer, updates the tag, runs `cargo update -p openstack-core`, fmt, Clippy
   and tests;
4. pushes a branch and opens a pull request titled with the new core version.

The version comparison accepts `v2026.2.0` and later `v2026.2.x` core releases.
If no newer release exists, it exits cleanly.

## Releases

Service repositories call `service-release.yml` from a manual workflow dispatch:

```sh
gh workflow run release.yml --repo tikloud/openstack-nova-rs -f version=34.1.0
```

The reusable workflow validates the version (see [`versioning.md`](versioning.md)),
runs fmt, Clippy and tests, refuses to overwrite an existing release and then
creates the tag `v<version>` and GitHub Release at the triggering commit.

The support repository has the equivalent release workflow validating
`2026.2.0`-style versions against `tooling/openstack-release.json`.

Releases do not run on every merge; a maintainer decides when a green commit is
released.

## Dependabot

Each repository has a `.github/dependabot.yml` with weekly grouped updates for:

- `cargo` (minor and patch grouped);
- `github-actions`.

Properties:

- Dependabot PRs trigger CI normally.
- `Cargo.toml` is hand-owned, so dependency bumps survive regeneration; the
  generator only replaces `src/apis` and `src/models`.
- Major version bumps (especially Topcoat in the future Console web app and
  Axum/Toasty in the future REST API services) should be reviewed and upgraded
  deliberately.
- Dependabot alerts, automated security fixes, secret scanning and push
  protection are enabled in repository settings.
- An organization-level Dependabot security update policy may open PRs for
  vulnerable dependencies.

The pinned generator JAR is not managed by Dependabot. Changing OpenAPI
Generator is a toolkit change: update `OPENAPI_GENERATOR_VERSION` and its SHA-256
in `install_generator.sh`, update cache keys, regenerate all affected services
and bump workflow pins.

## Workflow pin management

Reusable workflow references and `toolkit-ref` inputs are full 40-character
SHAs. To roll out a toolkit change:

1. push the toolkit commit;
2. update both SHA occurrences in every service caller workflow and the
   `release.yml` `uses` reference;
3. commit and push;
4. wait for green CI.

Dependabot can update action versions inside workflows, but cross-repository
reusable-workflow pins require this manual/scripted rollout because the caller
must pass the matching `toolkit-ref`.

## Security-related automation

- Default `GITHUB_TOKEN` permissions are read-only in CI workflows; write
  permissions are granted only to spec-update/core-update/release jobs that need
  them.
- Third-party actions are pinned to version tags managed by Dependabot;
  organization policy should restrict actions to approved sources.
- The generator is downloaded over HTTPS from the official OpenAPI Generator
  GitHub release and verified against a SHA-256 before use.
- Workflows never receive OpenStack credentials; live tests are not part of
  pull-request automation.
- Pull requests from forks do not receive repository secrets.

## Manual dispatch commands

```sh
# Spec refresh
gh workflow run spec-update.yml --repo tikloud/openstack-nova-rs

# Core dependency refresh
gh workflow run core-update.yml --repo tikloud/openstack-keystone-rs

# Release
gh workflow run release.yml --repo tikloud/openstack-keystone-rs -f version=30.0.0
```

Use `gh run list --repo <repo>` and `gh run view <run-id> --log-failed` to
inspect outcomes.
