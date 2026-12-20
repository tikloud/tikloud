# Product overview

## Mission

**Ti Kloud is a managed PaaS cloud provider based in La Réunion.** The goal is
to make it straightforward for organizations and developers in La Réunion and
the wider Indian Ocean region to deploy, run and operate applications and data
services on a cloud platform that is close to them, understandable, and
available in their language.

Ti Kloud is not intended to be a reseller of raw virtual machines disguised as a
PaaS, nor a console that requires customers to understand OpenStack. The
product is the managed platform: customers manage organizations, projects and
PaaS resources; Ti Kloud operates the underlying infrastructure.

## Status (20 December 2026)

- **Product stage:** pre-launch; product definition and design.
- **Implemented:** the Rust OpenStack client foundation and generation tooling
  used to build the platform.
- **Design only:** Console (`console.tikloud.org`), landing page
  (`tikloud.org`), control-plane architecture and customer tenancy model.
- **Not announced:** launch date, pricing, plans, SLAs, certifications,
  availability zones or exact launch catalog.

Public surfaces must state this status accurately until it changes.

## Target customers

| Customer | Need |
|---|---|
| **Local businesses and public-interest organizations** | Host applications and data in a trusted regional cloud, with French-language support and clear data-location information |
| **Development teams and agencies in La Réunion / Indian Ocean** | A managed place to deploy applications, databases and supporting services without operating a Kubernetes/OpenStack platform themselves |
| **Teams with data-location or latency concerns** | A platform designed around a La Réunion presence, with an explicit EU/regional data story rather than an unexplained default to distant regions |
| **Developers who value open, typed tooling** | A platform with a documented API and a Rust-based internal foundation, without requiring customers to use Rust |

We will validate these segments before launch. The landing page must not imply
that Ti Kloud already serves a named customer set.

## Planned launch offering: managed PaaS

The target experience is managed PaaS. Customers should be able to:

1. create a Ti Kloud account;
2. create or join an **organization**;
3. create **projects** inside the organization;
4. deploy and manage applications/containers and data services through the
   Console;
5. see usage, quotas and operation status;
6. manage members, roles and project access.

Indicative launch capabilities under consideration:

- managed application/container hosting;
- managed databases;
- project-level isolation and quotas;
- team/organization management;
- audit and operation history.

These are **candidate capabilities**, not a committed catalog. Before public
launch, product owners must record for each service:

- user-visible name and description;
- what is managed by Ti Kloud versus what the customer configures;
- supported languages/runtimes/versions and data-service engines;
- limits, quotas, regions and backup/restore behavior;
- pricing/plan or “not priced yet”;
- status (planned, beta, available, retired).

Underlying OpenStack resource types (flavors, images, networks, volumes, load
balancers, key pairs) are implementation details unless a product explicitly
exposes them.

## Value proposition

- **Built for La Réunion.** Local presence and a team that understands the
  regional context, timezone and language.
- **Managed by default.** Customers focus on their application and data; Ti
  Kloud operates the platform layers underneath.
- **French-first, bilingual by design.** The Console, landing page and
  customer-facing content are designed in French and English, not translated as
  an afterthought. Repository documentation is maintained in English.
- **Transparent operations.** Every provisioning action should produce a
  followable operation and a clear error with a request ID; usage and quotas are
  visible in the Console.
- **Open engineering foundation.** The platform's OpenStack client layer is
  public Rust code, versioned and tested, even though the managed service itself
  is commercial.

Claims about latency, uptime, sovereignty, certifications or cost savings need
measurements/legal review before appearing on the landing page.

## Data location and trust

Ti Kloud is based in La Réunion, an outermost region of the European Union. The
intended product story includes clarity about where customer data and backups
are stored and processed. Before launch, the following must be documented with
legal/technical review:

- hosting facilities and network paths;
- data residency and backup locations;
- subprocessors and support access;
- GDPR roles (controller/processor), records and data-subject request process;
- retention and deletion;
- incident response and breach notification;
- security certifications/audits (or an explicit statement that none exist yet).

The design goal of regional hosting is not a certification claim. See
[`security-compliance.md`](security-compliance.md).

## Billing

Billing is a later Console phase. The product may initially be offered with
manually managed subscriptions or onboarding; the public docs and landing page
must not describe self-service payment, invoices or usage-based pricing as
available until they are implemented. The data model should reserve room for
usage records, plans and invoices without implementing them prematurely.

## Product principles

1. **Customer language, not infrastructure language.** The Console talks about
   organizations, projects, applications, databases, usage and operations; not
   Keystone tenants, Nova flavors or Cinder volumes by default.
2. **Hide OpenStack, do not fight it.** Ti Kloud uses OpenStack underneath and
   maps tenant isolation onto its projects, but customers do not manage
   OpenStack directly.
3. **One organization/project boundary.** Every resource belongs to one project
   and is accessible only through an organization membership appropriate to the
   action.
4. **Asynchronous by honesty.** Provisioning is shown as an operation with a
   state and timeline, not a fake instant success.
5. **No surprise bill or quota.** Show quotas/usage clearly; billing later must
   not be implied to be free forever.
6. **Bilingual from the start.** French and English content, UI strings and
   emails are part of the definition of done for customer-facing features.
7. **Local, durable, measurable.** Prefer regional hosting, backups and
   observability over vague “sovereign cloud” marketing.
8. **Design before claims.** Landing/Console copy must be backed by implemented
   behavior or explicitly labelled planned.

## Non-goals

- Being an OpenStack distribution, installer or public cloud control plane for
  infrastructure operators.
- Exposing raw OpenStack dashboards/API credentials as the primary customer
  experience.
- Becoming a general-purpose IaaS provider at launch; infrastructure access is
  not the initial product.
- Providing a full billing/finance suite in the first Console release.
- Launching in multiple regions before the La Réunion foundation is solid.
- Claiming official OpenStack affiliation or unearned compliance
  certifications.

## Success signals for the first public milestone

- A visitor understands within one screen that Ti Kloud is a managed PaaS
  provider based in La Réunion, in French or English.
- A prospective customer can contact Ti Kloud / join the launch list through a
  real, working destination.
- A signed-up customer can create an organization, a project and see the
  project overview in the Console, with French/English switching.
- Platform staff can invite members, assign roles and see an audit trail.
- Errors and background provisioning states are understandable and
  attributable to an operation/request ID.
- Public copy contains no unverified availability, pricing, SLA or compliance
  claims.

## Open product decisions

- Exact launch catalog and naming of PaaS services.
- Whether applications are deployed as containers, buildpacks, source builds or
  another abstraction.
- Supported database engines and managed add-ons.
- Free tier/trial, pricing model and billing timing.
- Domain names: confirm `tikloud.org` and `console.tikloud.org`.
- Default French URL structure and whether English lives under `/en`.
- Support channels, hours and language commitments.
- Data-center/provider partners in La Réunion and backup geography.
- Legal entity, terms of service, privacy policy and DPA.
