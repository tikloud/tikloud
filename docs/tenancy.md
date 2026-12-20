# Tenancy model

## Concepts

```text
Ti Kloud Account
   └── Organization membership (role)
          └── Organization
                 ├── Members and invitations
                 ├── Projects
                 │      ├── Project memberships / access
                 │      ├── Quotas and usage
                 │      ├── PaaS resources (applications, databases, …)
                 │      └── Operations and audit
                 └── Billing account / plan (later phase)
```

An account is a person. An organization is the management and collaboration
boundary. A project is the isolation and quota boundary for resources. A
resource belongs to exactly one project.

## Account

- A Ti Kloud account represents one person with a verified email address,
  credentials/passkeys or external identity, locale (`fr` or `en`) and security
  settings.
- Accounts are global to Ti Kloud, not tied to one organization; the Console
  lets a user switch between organizations they belong to.
- Account deletion is blocked or transferred if the account is the sole owner
  of an organization with active resources.
- Accounts do not correspond one-to-one with Keystone users from the customer's
  point of view. Any internal mapping is a platform implementation detail.

## Organization

- Holds members, invitations, projects and (later) billing/plan information.
- Has a display name, URL-safe slug, status and audit history.
- Organization roles are evaluated by the control plane for organization-wide
  actions; project roles apply inside a project.
- A user may belong to multiple organizations with different roles.
- Organization deletion requires explicit confirmation, no active projects (or
  a defined cleanup workflow) and safeguards against accidental loss.

### Proposed initial organization roles

| Permission | Owner | Admin | Member |
|---|---:|---:|---:|
| View organization and projects | ✓ | ✓ | ✓ |
| Create projects | ✓ | ✓ | — |
| Manage project access | ✓ | ✓ | per project role |
| Invite/remove members | ✓ | ✓ | — |
| Change organization settings | ✓ | ✓ | — |
| Transfer ownership / delete organization | ✓ | — | — |
| Billing and payment methods (later) | ✓ | optional | — |

A `Billing` role is planned for the later billing phase. Roles are enforced
server-side by the control plane; UI hiding is not the security boundary.

## Membership and invitations

- An invitation targets an email address, organization, role and optional
  project access; it has an expiry and single-use token.
- Accepting an invitation creates membership; the invitee must be authenticated
  with that email (or explicitly accept after verifying it).
- Removing a member revokes sessions' organization access immediately and is
  audited.
- An organization must always retain at least one owner; transferring ownership
  is explicit.

## Project

A project groups resources, quotas, access and operations for a team or
environment (for example `production`, `staging`, `client-acme`).

- Projects belong to one organization and cannot be moved between
  organizations without an explicit migration workflow (planned/deferred).
- Each project has a console slug/ID, display name, description and status.
- On creation, the platform provisions an isolated internal tenancy and quota
  allocation. The customer does not manage Keystone directly.
- Project members can have project roles (proposed): `maintainer`, `developer`,
  `viewer`. Organization owners/admins have implicit project administration
  consistent with the role matrix.
- Deleting a project is destructive: it requires confirmation, shows resources
  that will be removed, and schedules asynchronous cleanup.

## PaaS resources

Initial resource types under consideration (launch catalog open):

- **Application / container service** — a deployed workload with configuration,
  releases, domains and runtime status;
- **Managed database** — a database instance/service with engine, plan,
  connection information and backup policy;
- future managed services (queues, caches, object storage, etc.) as the catalog
  is defined.

Every resource:

- belongs to one project;
- has a console ID plus an internal provider/resource mapping;
- is created and changed through operations, not direct DB edits;
- appears in usage/quota views;
- records audit events and provider request IDs;
- is removed when its project is deleted.

Underlying infrastructure identifiers (Nova instance IDs, Cinder volume IDs,
Neutron network IDs, Heat/Magnum/etc. resources) are stored internally and
shown only where operationally necessary.

## Quotas and usage

- Quotas are visible at project level (and optionally organization summary):
  for example applications, databases, compute/storage capacity, domains.
- The exact quota units depend on the launch catalog and must not be promised
  in public docs before definition.
- Quota checks happen in the control plane before provisioning; OpenStack quotas
  provide a second layer where applicable.
- Usage is recorded from platform lifecycle events and reconciled with provider
  measurements where available. Billing consumes these records in a later
  phase.
- Admins see quota status and can request increases; approval workflow is a
  later feature.

## Operations and audit

- Long-running work is represented as an **operation** with project,
  resource, action, actor, state, timestamps, timeline and provider request ID.
- Customers see operations for their projects; organization admins see
  organization-level audit events; platform staff access is itself audited.
- Audit records are append-only and exclude secrets, passwords, tokens and raw
  provider credentials.

## Lifecycle summary

| Entity | Create | Suspend/Disable | Delete |
|---|---|---|---|
| Account | Sign up + verify email | Security/admin action (planned) | After memberships/ownership resolved |
| Organization | Onboarding or dashboard | Billing/abuse or admin action (later) | Owner request with safeguards |
| Invitation | Invite by email | Expire/revoke | Accepted/expired/revoked |
| Project | Org owner/admin creates | Quota/status action (planned) | Confirmed async cleanup |
| Resource | Provisioning operation | Service-specific action | Delete operation |

## Open decisions

- Whether organization owners/admins are implicit project maintainers or need
  explicit project membership.
- Exact role names and granular permissions (especially billing/usage access).
- Quota units, enforcement thresholds and increase workflow.
- Organization-to-OpenStack mapping (domain vs platform grouping), and whether
  one organization can span multiple projects on one or multiple clusters.
- Project transfer/migration semantics between organizations.
- Account deletion and data retention timelines under GDPR.
