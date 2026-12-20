# ADR 0002: Ti Kloud product direction and repository roles

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

Earlier documentation framed Tikloud as a Rust OpenStack SDK organization with a
generic Horizon-style OpenStack console. The actual product direction is:

- **Ti Kloud** — a managed PaaS cloud provider based in La Réunion;
- **Console** — the customer web application at `console.tikloud.org` for
  managing organizations, members, projects and PaaS resources;
- **landing page** — the public discovery site for Ti Kloud (planned
  `tikloud.org`);
- **`tikloud/tikloud`** — global documentation for the Ti Kloud project;
- **Rust OpenStack clients** — internal platform foundation, not the public
  product identity.

The target launch offering is managed PaaS. Customers authenticate with Ti Kloud
accounts, not Keystone accounts. Billing is a later phase. Customer-facing
surfaces (UI, landing content, emails) are bilingual French/English, with French
default for the La Réunion audience; repository documentation is English.

## Decision

1. Rewrite global docs, Console docs and landing-page docs around Ti Kloud's
   PaaS provider mission, customer tenancy and public product surfaces.
2. Treat OpenStack as the execution substrate behind a Ti Kloud control plane.
   The Console calls the control plane; browsers never receive OpenStack
   credentials or tokens.
3. Use Ti Kloud accounts as the customer identity. Keystone remains internal
   platform infrastructure; SSO/OIDC is a later extension.
4. Model Console tenancy as **account → organization membership → project →
   PaaS resources**, with quotas, operations, audit and usage; billing is
   deferred.
5. Describe managed PaaS capabilities as candidate/planned until the exact
   launch catalog is decided. Do not present raw OpenStack resources as the
   customer product.
6. Make French and English the languages of customer-facing surfaces (UI,
   landing content, emails, public copy), with French default. Repository
   documentation is maintained in English.
7. Keep the implemented Rust client foundation technically documented as the
   platform's infrastructure layer; avoid reintroducing SDK-first framing into
   the product story.
8. Public claims about pricing, availability, SLAs, certifications or data
   residency require product/legal confirmation and bilingual review.

## Consequences

- The Console's identity, data model, UI and security design no longer assume a
  user signs in directly to Keystone or registers arbitrary OpenStack clouds.
- A future Ti Kloud control-plane service/repository is required (or Console
  backend must host that boundary initially); this is an open implementation
  decision.
- Landing-page content targets prospective customers rather than SDK users and
  must remain consistent with global product docs.
- Client repositories stay valid technically but are no longer the public
  description of Ti Kloud.
- Bilingual review becomes part of every customer-facing change.
- Some previously written Console/landing documents are superseded and should
  be rewritten, not treated as historical product commitments.
