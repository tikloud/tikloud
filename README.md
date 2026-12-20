# Ti Kloud

**English** | [Français](README.fr.md)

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

The customer-facing language is **French**, with **English** available. Public
surfaces and product documentation are designed for both languages.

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
console.tikloud.org
   │  Ti Kloud account + organization / project context
   ▼
Ti Kloud control plane / platform API
   ├── accounts, organizations, memberships, invitations, roles
   ├── projects, quotas, usage
   ├── PaaS provisioning and operations
   ├── audit and platform administration
   └── encrypted service credentials
          │
          ▼
OpenStack infrastructure                 Rust OpenStack client foundation
Keystone · Nova · Neutron · Cinder · …   openstack-core + service clients
```

- Customers authenticate with **Ti Kloud accounts**, not Keystone credentials.
- The Console is the web application where customers manage their
  organizations and projects. It calls the Ti Kloud control plane rather than
  exposing OpenStack directly to the browser.
- The control plane maps organizations/projects to isolated OpenStack tenancy
  and uses the Rust client foundation to provision and operate infrastructure.
- The exact repository/deployment boundary between the Console backend and the
  control plane is an implementation decision. The service boundary is part of
  the architecture.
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
| [`docs/product.md`](docs/product.md) · [Français](docs/product.fr.md) | Ti Kloud vision, customers, managed PaaS and open product decisions |
| [`docs/architecture.md`](docs/architecture.md) | Console, control plane, OpenStack infrastructure and client foundation |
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

- **Customer-facing surfaces** — landing page, Console UI, onboarding, legal
  notices and product documentation — are designed for **French and English**,
  with French as the default for the La Réunion audience.
- **Global product documentation** is available in French and English; the
  product overview is published in both languages.
- **Engineering documentation** for the OpenStack client foundation is
  English-first technical material. Customer-facing feature claims must still
  be reviewed in both languages.
- Translations are versioned with the source; an out-of-date translation must
  not introduce claims that are absent from the current product documentation.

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
