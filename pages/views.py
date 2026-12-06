"""Views for the public marketing site."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods
from django.views.generic import TemplateView

from .content import FAQ_ITEMS
from .forms import WaitlistForm
from .models import WaitlistEntry
from .structured_data import build_breadcrumb_structured_data, build_home_structured_data


def home_context(*, waitlist_form: WaitlistForm | None = None) -> dict[str, Any]:
    """Context shared by the homepage and invalid waitlist submissions."""

    form = waitlist_form if waitlist_form is not None else WaitlistForm()
    return {
        "waitlist_form": form,
        "faq_items": FAQ_ITEMS,
        "structured_data": build_home_structured_data(FAQ_ITEMS),
    }


class HomeView(TemplateView):
    template_name = "pages/home.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(home_context())
        return context


class PrivacyView(TemplateView):
    template_name = "pages/privacy.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["structured_data"] = build_breadcrumb_structured_data(
            _("Privacy notice"), reverse("pages:privacy")
        )
        return context


class TermsView(TemplateView):
    template_name = "pages/terms.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["structured_data"] = build_breadcrumb_structured_data(
            _("Terms of use"), reverse("pages:terms")
        )
        return context


def _waitlist_success(request: HttpRequest) -> HttpResponseRedirect:
    messages.success(
        request,
        _("Thanks — you're on the list. We'll be in touch when early access opens."),
    )
    return redirect(f"{reverse('pages:home')}#waitlist")


@require_http_methods(["GET", "POST"])
def waitlist_signup(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect(f"{reverse('pages:home')}#waitlist")
    form = WaitlistForm(request.POST)
    # Silently accept honeypot submissions so bots do not learn the field name.
    if request.POST.get("website"):
        return _waitlist_success(request)
    if not form.is_valid():
        return render(
            request,
            "pages/home.html",
            home_context(waitlist_form=form),
            status=400,
        )
    WaitlistEntry.objects.get_or_create(
        email=form.cleaned_data["email"],
        defaults={"source": "home"},
    )
    return _waitlist_success(request)


def robots_txt(_request: HttpRequest) -> HttpResponse:
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Disallow: /i18n/",
        "Disallow: /waitlist/",
        "Disallow: /__debug__/",
        "",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
