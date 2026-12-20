# Ti Kloud

Ti Kloud is a managed **PaaS cloud provider based in La Réunion**. We are
building a cloud platform that lets developers and organizations deploy, run
and operate their applications and data close to home, with a French-first,
bilingual experience and local support.

> **Status: pre-launch.** Ti Kloud is being designed and built. The Console,
> landing page and public platform API do not exist as working products yet.
> The Rust OpenStack client foundation is implemented and released; it is an
> internal building block of the platform, not the product itself.

## Product surfaces

| Surface | Purpose | Location | Status |
|---|---|---|---|
| **Console** | Web application where customers manage their organizations, members, projects and PaaS resources | <https://console.tikloud.org> (planned) | Design phase |
| **Landing page** | Public discovery site for prospective customers | <https://tikloud.org> (planned) | Design phase |
| **Global documentation** | Product, platform, tenancy, security, roadmap and engineering docs | this repository | Living documentation |
| **Platform foundation** | Rust OpenStack clients, shared core and generation tooling | `tikloud/openstack-*` | Implemented foundation |

The customer-facing language is **French**, with **English** available. Customer-facing
surfaces are designed for both languages; repository documentation is maintained in
English.

## What Ti Kloud will offer

The planned launch offering is a **managed PaaS** experience: customers work
with applications, data services and projects through Ti Kloud, without having
to operate OpenStack or raw cloud infrastructure themselves. The exact launch
catalog and packaging are still being defined and will be documented before any
public availability claim is made.

Billing is a **later phase** of the Console. Pricing, plans, SLAs and
certifications are not announced.

## Platform architecture

```text
Customer
   │  French / English, browser
   ▼
console.tikloud.org — Topcoat web application
   pages · forms · browser sessions · CSRF · localized UI
   │  server-to-server REST calls
   ▼
Ti Kloud REST API services — Axum
   ├── identity: accounts, verification, invitations, memberships, roles
   ├── organizations, projects, quotas, usage
   ├── PaaS provisioning, operations, audit, platform administration
   ├── Toasty ORM → PostgreSQL
   └── encrypted OpenStack service credentials
          │
          ▼
OpenStack infrastructure                 Rust OpenStack client foundation
Keystone · Nova · Neutron · Cinder · …   openstack-core + service clients
```

- Customers authenticate with **Ti Kloud accounts**, not Keystone credentials.
- The Console is a **Topcoat** web application where customers manage their
  organizations and projects. Topcoat handles pages, forms, browser sessions
  and CSRF; it does not expose OpenStack or own domain database tables.
- The **Axum REST API services** own platform domain logic and persistence
  (Toasty), enforce organization/project authorization, run provisioning and
  operations, and hold encrypted OpenStack service credentials. Topcoat calls
  these APIs server-side; browsers do not call Axum or OpenStack directly in the
  first architecture.
- A future public Ti Kloud automation API uses the same Axum REST API layer
  with API-token authentication.
- The repository/deployment split for the Axum API services is still an open
  decision (a separate API repository is expected).
- Billing, organization SSO and additional regions are later phases.

See [`docs/architecture.md`](docs/architecture.md) and
[`docs/tenancy.md`](docs/tenancy.md).

## Repository map

| Repository | Role |
|---|---|
| [`tikloud/tikloud`](https://github.com/tikloud/tikloud) | Global Ti Kloud documentation (this repository) |
| [`tikloud/console`](https://github.com/tikloud/console) | Design documentation for `console.tikloud.org` |
| [`tikloud/landing-page`](https://github.com/tikloud/landing-page) | Design documentation for the Ti Kloud landing page |
| [`tikloud/openstack-rust`](https://github.com/tikloud/openstack-rust) | Shared `openstack-core`, generation tooling and workflows |
| [`tikloud/openstack-keystone-rs`](https://github.com/tikloud/openstack-keystone-rs) | Keystone API client used by the platform |
| [`tikloud/openstack-glance-rs`](https://github.com/tikloud/openstack-glance-rs) | Glance API client |
| [`tikloud/openstack-nova-rs`](https://github.com/tikloud/openstack-nova-rs) | Nova API client |
| [`tikloud/openstack-placement-rs`](https://github.com/tikloud/openstack-placement-rs) | Placement API client |
| [`tikloud/openstack-neutron-rs`](https://github.com/tikloud/openstack-neutron-rs) | Neutron API client |
| [`tikloud/openstack-cinder-rs`](https://github.com/tikloud/openstack-cinder-rs) | Cinder API client |
| [`tikloud/openstack-swift-rs`](https://github.com/tikloud/openstack-swift-rs) | Swift API client |
| [`tikloud/openstack-ironic-rs`](https://github.com/tikloud/openstack-ironic-rs) | Ironic API client |
| [`tikloud/openstack-octavia-rs`](https://github.com/tikloud/openstack-octavia-rs) | Octavia API client |
| [`tikloud/openstack-designate-rs`](https://github.com/tikloud/openstack-designate-rs) | Designate API client |
| [`tikloud/openstack-manila-rs`](https://github.com/tikloud/openstack-manila-rs) | Manila API client |
| [`tikloud/openstack-barbican-rs`](https://github.com/tikloud/openstack-barbican-rs) | Barbican API client |
| [`tikloud/openstack-magnum-rs`](https://github.com/tikloud/openstack-magnum-rs) | Magnum API client |
| [`tikloud/openstack-cyborg-rs`](https://github.com/tikloud/openstack-cyborg-rs) | Cyborg API client |

## Documentation

| Document | Contents |
|---|---|
| [`docs/README.md`](docs/README.md) | Documentation index and reading paths |
| [`docs/product.md`](docs/product.md) | Ti Kloud vision, customers, managed PaaS and open product decisions |
| [`docs/architecture.md`](docs/architecture.md) | Topcoat web app, Axum REST API services, Toasty, OpenStack infrastructure and client foundation |
| [`docs/tenancy.md`](docs/tenancy.md) | Accounts, organizations, roles, projects, quotas and resources |
| [`docs/security-compliance.md`](docs/security-compliance.md) | Security model, data location, GDPR and compliance status |
| [`docs/console.md`](docs/console.md) | Summary of the Console and link to its canonical docs |
| [`docs/landing-page.md`](docs/landing-page.md) | Summary of the Ti Kloud discovery site |
| [`docs/repositories.md`](docs/repositories.md) | Repository catalog, client versions and dependencies |
| [`docs/openstack-support.md`](docs/openstack-support.md) | OpenStack 2026.2 foundation coverage and spec provenance |
| [`docs/versioning.md`](docs/versioning.md) | Client, core, Console and landing versioning |
| [`docs/development.md`](docs/development.md) | Client/tooling engineering and future product repo development |
| [`docs/automation.md`](docs/automation.md) | Client foundation CI, bots, releases and protections |
| [`docs/roadmap.md`](docs/roadmap.md) | Current state, delivery phases and known gaps |
| [`docs/decisions/`](docs/decisions/) | Architecture and documentation decision records |
| [`SECURITY.md`](SECURITY.md) | Vulnerability reporting and scope |

## Language policy

- **Customer-facing surfaces** — landing page, Console UI, onboarding, emails
  and legal notices — are planned in **French and English**, with French as the
  default for the La Réunion audience.
- **Repository documentation** (global, Console, landing-page and engineering
  docs) is maintained in **English**. The French and English public-site and
  product UI copy will be produced when those surfaces are implemented.
- Customer-facing feature claims must still be reviewed in both languages before
  publication.
- A translation must never introduce a claim absent from the current English
  product documentation.

## Contributing and security

- Product decisions and public claims are recorded in this documentation before
  they appear on the landing page or Console.
- Report vulnerabilities privately as described in [`SECURITY.md`](SECURITY.md).
- Do not put credentials, customer data or private infrastructure details in
  documentation or examples.

## Legal

Ti Kloud is an independent project and is not an official OpenStack project.
OpenStack is a registered trademark of the OpenInfra Foundation. “La Réunion”
refers to the French overseas department and outermost region in the Indian
Ocean where Ti Kloud is based.

## License

Apache-2.0.
