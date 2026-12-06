"""Marketing copy that is shared by templates and structured data."""

from __future__ import annotations

from dataclasses import dataclass

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class FAQItem:
    question: str | Promise
    answer: str | Promise


FAQ_ITEMS: tuple[FAQItem, ...] = (
    FAQItem(
        question=_("What is Ti Kloud?"),
        answer=_(
            "Ti Kloud is an open-source PaaS for deploying web applications from Git. "
            "It is being built in public, and the waitlist is the first way to get involved."
        ),
    ),
    FAQItem(
        question=_("Is Ti Kloud available today?"),
        answer=_(
            "Not as a hosted service. You can read the source, run the current Django "
            "application locally or with Docker, and join the waitlist for hosted early access."
        ),
    ),
    FAQItem(
        question=_("Is Ti Kloud open source?"),
        answer=_("Yes. The source code is published on GitHub under the MIT license."),
    ),
    FAQItem(
        question=_("Can I self-host it?"),
        answer=_(
            "The current codebase includes a Docker image, production settings, and health "
            "checks, so you can run the application yourself. The deployment features are "
            "still in development."
        ),
    ),
    FAQItem(
        question=_("Which frameworks will be supported?"),
        answer=_(
            "Framework support is not finalized yet. Tell us what you deploy by joining the "
            "waitlist, or open an issue on GitHub."
        ),
    ),
    FAQItem(
        question=_("How will deployments work?"),
        answer=_(
            "The intended flow is: connect a repository, configure the build and environment, "
            "deploy, and share the URL. Preview environments for every branch are on the roadmap."
        ),
    ),
    FAQItem(
        question=_("Can I use a custom domain?"),
        answer=_(
            "Custom domains and automatic TLS are planned for early access. They are not "
            "available in the waitlist today."
        ),
    ),
    FAQItem(
        question=_("Is there a free plan?"),
        answer=_(
            "Self-hosting is free under the MIT license. Pricing for managed hosting has not "
            "been announced."
        ),
    ),
    FAQItem(
        question=_("What happens when a deployment fails?"),
        answer=_(
            "The design keeps the previous release running and surfaces the build logs. "
            "Rollbacks are on the roadmap."
        ),
    ),
    FAQItem(
        question=_("How are environment variables managed?"),
        answer=_(
            "Environment variables are planned per environment and stored outside your "
            "repository."
        ),
    ),
)
