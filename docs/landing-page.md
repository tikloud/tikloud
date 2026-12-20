# Landing page

**Repository:** <https://github.com/tikloud/landing-page>  
**Planned address:** <https://tikloud.org>  
**Status:** design documentation only — no site code yet

The landing page is the public discovery site for Ti Kloud. It introduces the
project to prospective customers and directs them to the Console, documentation
or a real contact/waitlist destination.

## Purpose

- Explain **Ti Kloud** in customer language: a managed PaaS cloud provider based
  in La Réunion.
- Present the planned benefits and PaaS experience without exposing OpenStack
  implementation details as the main story.
- Offer an honest call to action depending on launch stage:
  - before launch: contact / join launch list when a real destination exists;
  - after launch: open `console.tikloud.org` and/or documentation.
- Provide French and English versions, with **French by default**.

## What it must not do

- Advertise CLI/SDK repositories as the product; the Rust clients are platform
  foundation, not the Ti Kloud customer offering.
- Show pricing, plans, SLAs, certifications or service availability that are not
  confirmed in global product docs.
- Claim the Console is available before it is deployed.
- Claim official OpenStack affiliation.

## Planned bilingual content

The canonical copy outline lives in the landing-page repository, with full
French and English content documents:

- [Landing-page repository](https://github.com/tikloud/landing-page)
- [English content brief](https://github.com/tikloud/landing-page/blob/main/docs/content.md)
- [French content brief](https://github.com/tikloud/landing-page/blob/main/docs/content.fr.md)
- [Site design](https://github.com/tikloud/landing-page/blob/main/docs/site-design.md)
- [Hosting options](https://github.com/tikloud/landing-page/blob/main/docs/hosting.md)

## Relationship to other repos

- **Global product facts** (catalog, status, pricing, legal wording) come from
  this repository; the landing page must be updated when they change.
- **Console availability/status** comes from `tikloud/console`; the landing page
  must not link to an unavailable Console as if it were live.
- **Domain ownership:** confirm `tikloud.org` and DNS/CDN ownership before
  deployment. `console.tikloud.org` is a separate application.
