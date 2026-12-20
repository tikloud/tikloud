# Security and compliance

## Status

Ti Kloud is pre-launch. This document records security and compliance **design
goals and decisions**; it is not a certification, legal opinion or statement
that controls are already operational. Before launch, legal and technical
reviews must validate the public claims.

## Security objectives

1. Customers authenticate to Ti Kloud with their Ti Kloud account and never
   receive OpenStack/Keystone credentials or infrastructure tokens.
2. Tenant isolation is enforced by the control plane and backed by isolated
   OpenStack projects and scoped service credentials.
3. Secrets, credentials and customer data are encrypted and kept within the
   approved hosting/residency boundary.
4. Every privileged or destructive action is authorized server-side, produces an
   operation where asynchronous and is audited.
5. Public surfaces (landing, Console) do not leak customer data, platform
   internals or unverified security/compliance claims.
6. Vulnerabilities can be reported and handled privately.

## Identity and access

- **Customer identity:** Ti Kloud accounts with verified email, secure password
  hashing (planned Argon2id or equivalent), session management and optional MFA.
  Organization SSO/OIDC/SAML is a later phase.
- **Console sessions:** server-side sessions referenced by opaque, HttpOnly,
  Secure, `__Host-` cookies on `console.tikloud.org`; CSRF and Origin checks for
  state-changing requests; session rotation on login/privilege change.
- **Organization/project RBAC:** enforced by the control plane; see
  [`tenancy.md`](tenancy.md). UI visibility is not authorization.
- **Platform staff access:** least privilege, separate from customer roles,
  strong authentication and audit; break-glass access is logged and reviewed.
- **OpenStack service credentials:** per-project or narrowly scoped service
  accounts/session credentials, stored encrypted in the control plane (or a
  dedicated secret store), rotated, never returned to browsers/logs. OpenStack
  token caching stays server-side.

## Tenant isolation

Layers of isolation:

1. **Application layer:** every Console/control-plane query includes
   organization/project scope; isolation tests cover cross-tenant reads and
   mutations.
2. **Identity layer:** organization membership/project role checks before any
   action.
3. **OpenStack layer:** separate Keystone project for each Ti Kloud project,
   scoped service credentials, project quotas and network/storage isolation
   appropriate to the PaaS runtime.
4. **Data layer:** logs, caches, backups and usage records carry tenant
   identifiers and are protected from cross-tenant access.

Sharing at the OpenStack layer (for example shared external networks or public
images) is controlled by the platform and does not expose one tenant's resources
to another.

## Data location and GDPR

Ti Kloud is based in **La Réunion**, a French outermost region and part of the
European Union. The intended customer promise includes clarity on where data is
stored and processed. That promise is not yet a public legal commitment.

Before launch, document and approve:

- production hosting location(s) and provider(s);
- primary data, backups, logs and disaster-recovery copies;
- support access paths and any remote administration;
- subprocessors and their locations;
- data controller/processor roles for each processing activity;
- lawful bases, records of processing and DPIA where required;
- retention/deletion schedule and customer export/delete procedures;
- data-subject request handling and contact;
- cross-border transfer analysis if any processing/support occurs outside the
  EU;
- breach detection, notification timelines and incident contacts.

Public wording must distinguish design goals ("designed to keep data in…")
from verified/legal commitments once contracts and infrastructure exist.

## Encryption and secrets

- TLS for all public and platform-internal traffic where supported; HSTS on
  public HTTPS origins.
- Encryption at rest for databases, backups and object storage using
  provider/disk encryption.
- Application-level AEAD encryption for secrets persisted by Console/control
  plane (service credentials, provider tokens, sensitive settings), with keys
  supplied externally to the database and rotation support.
- Secrets are excluded from logs, error messages, traces, audit and analytics by
  construction and tested with canary values.
- No secrets in source control or CI; production access through short-lived
  credentials/secret manager where possible.

## Application security

- Secure SDLC: design review for auth/tenancy/provisioning; dependency scanning
  (Dependabot/security updates); secret scanning and push protection; branch
  protection and CI checks before production.
- Web security: CSRF, output encoding, Content Security Policy, clickjacking
  protection, secure cookies, login rate limiting and generic authentication
  errors.
- Input validation at Console/control-plane boundaries; provider calls use
  typed clients and allow-listed operations rather than arbitrary user-supplied
  API paths.
- File/upload handling is bounded and scanned as applicable if the PaaS catalog
  accepts archives/images.
- Background workers validate tenant context on every job and use idempotent,
  reconciled steps.

## Operations and incident response

- Structured logs and metrics with organization/project/operation IDs; no
  secrets. Alerts for provisioning failures, auth anomalies, quota/abuse and
  storage/database health.
- Backups tested for restore; encryption keys stored separately from backups.
- Incident response plan with roles, severity levels, customer communication
  (French/English) and regulatory notification assessment.
- Vulnerability management with risk-based remediation windows.
- Change management: reviewed pull requests, CI, staged rollout, rollback plan
  for database migrations and provisioning changes.

## Compliance status

At the time of writing:

- **No security certification or audit report has been obtained or announced.**
- No public SLA, uptime guarantee or specific regulatory certification is
  offered.
- Compliance with GDPR and French/EU law is a design requirement, but requires
  legal review, records and contractual documents before launch.
- The landing page and Console must not display badges such as “ISO 27001”,
  “SOC 2”, “HDS” or “GDPR certified” unless genuinely obtained and scoped.

Future decisions: whether to pursue ISO 27001, HDS or other certifications
depends on target customers and public-sector requirements.

## Shared responsibility

- **Ti Kloud:** platform, Console, control plane, hosting, OpenStack
  infrastructure, managed service operations, backups offered by the plan,
  patching of managed components.
- **Customer:** account security (passwords/MFA), organization membership and
  role assignments, application code/configurations, data content, access
  keys/secrets they configure, and use of services within acceptable-use policy.

The exact split for each managed service must be documented before launch.

## Reporting vulnerabilities

Follow [`SECURITY.md`](../SECURITY.md). Do not include real customer data or
credentials in reports.
