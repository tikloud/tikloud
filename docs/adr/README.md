# Architecture decision records

Architecture decision records (ADRs) capture decisions that are costly to
reverse: data models, authentication, infrastructure, dependencies, API
contracts, and vendor choices. They explain **why** the code looks the way it
does and what was rejected.

## Index

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-keystone-authentication.md) | Keystone authentication for application and admin access | Accepted |
| [0002](0002-internationalization-and-language-urls.md) | Internationalization and language URLs | Accepted |

## When to write one

Write an ADR before implementing a decision that:

- changes the data model or public API contract in a way that is hard to undo,
- adds or replaces a significant dependency or external service,
- changes authentication, authorization, or secrets handling,
- changes deployment, observability, or backup strategy,
- has alternatives the team is likely to revisit.

Small refactors, bug fixes, and routine dependency bumps do not need an ADR.

## Process

1. Copy [template.md](template.md) to `NNNN-short-title.md`, using the next
   four-digit number.
2. Fill in context, options, decision, and consequences. Keep it short enough
   to read in a few minutes.
3. Open the ADR in the same pull request as the change, or earlier.
4. Add it to the index above.
5. ADRs are append-only. Do not rewrite an accepted record; supersede it with a
   new ADR and update the old record's status to `Superseded by NNNN`.
