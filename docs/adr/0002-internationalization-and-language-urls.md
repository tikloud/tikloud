# 0002. Internationalization and language URLs

- **Status:** Accepted
- **Date:** 2026-12-05
- **Deciders:** tikloud maintainers
- **Related:** `docs/i18n.md`, `docs/setup.md`, `docs/deploy.md`

## Context

tikloud is a server-rendered Django 6.1 application with a public landing page
and authenticated account pages. All user-facing copy previously lived directly
in templates and Python modules. The project needs to be ready for additional
languages without changing its existing English URLs or adding a runtime
gettext dependency.

The important constraints are:

- English is the source language and the only locale needed today.
- The landing page should remain crawlable and shareable in each language.
- Authenticated pages should follow the user's selected language.
- Health probes, the admin, and the language-selection endpoint must remain
  stable, unprefixed URLs.
- The production image is `python:3.15-slim` and intentionally contains no
  build toolchains.

## Options considered

### Option A — Cookie/session only, no URL prefixes

Pros: no URL changes and the least template work. Cons: every language shares
one URL, which is poor for search indexing and cannot be shared in a specific
language.

### Option B — Prefix every language

Pros: unambiguous URLs. Cons: changes every existing URL, including `/`, and
forces redirects or new links for current deployments.

### Option C — Prefix non-default languages

Use `i18n_patterns` with `prefix_default_language=False`. English stays at
`/...`; a later locale is served at `/<language-code>/...`. Combine this with
the standard `set_language` view and a language cookie.

Pros: preserves existing English URLs, gives translated pages distinct,
shareable, crawlable URLs, and uses Django's tested language negotiation.

Cons: the UI must be fully wrapped now so adding a locale is only a catalog
change; authentication redirects must be language-aware.

### Catalog handling

Committing only `.po` files keeps the repository text-based and reviewable.
Compiling `.mo` files in a dedicated Docker stage and in CI avoids adding GNU
gettext to the runtime image.

## Decision

We will:

- keep English as `LANGUAGE_CODE` and initially list only English in
  `LANGUAGES`;
- use `LocaleMiddleware`, `i18n_patterns(prefix_default_language=False)`,
  `set_language`, and a `tikloud-language` cookie;
- leave `/admin/`, `/health`, `/readyz`, and `/i18n/setlang/` outside the
  language prefixes;
- wrap all current user-facing strings with gettext now, even though no second
  locale is active;
- make `LOGIN_URL`, `LOGIN_REDIRECT_URL`, and `LOGOUT_REDIRECT_URL` lazy URL
  reversals;
- commit `.po` catalogs, ignore `.mo` files, and compile catalogs in CI and a
  dedicated Docker build stage;
- render the language switcher only when more than one language is configured.

## Consequences

Adding a language becomes a configuration and translation task: add it to
`LANGUAGES`, run `make messages LANGUAGES="en <code>"`, translate the `.po`,
compile, and add tests. Existing English URLs and bookmarks remain valid.

The main costs are the one-time wrapping of all templates and the need to keep
catalogs current when copy changes. Marketing translations will still need
native-speaker review when a non-English locale is added. The existing
`LANGUAGE_BIDI` handling leaves room for right-to-left locales.

The Docker build now runs an extra gettext stage, and CI installs GNU gettext
before compiling catalogs. Neither adds a Python dependency or a runtime
toolchain.

## References

- Django translation documentation: <https://docs.djangoproject.com/en/6.1/topics/i18n/translation/>
- `docs/i18n.md`
