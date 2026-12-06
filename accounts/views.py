"""Application authentication views."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from . import keystone
from .forms import KeystoneAuthenticationForm


class KeystoneLoginView(LoginView):
    """Collect credentials and hand them to the Keystone backend."""

    template_name = "accounts/login.html"
    authentication_form = KeystoneAuthenticationForm
    redirect_authenticated_user = True


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """Revoke the token at Keystone when possible, then end the local session."""
    stored = keystone.get_stored_session(request)
    if stored is not None:
        keystone.revoke_token(stored.token)

    auth_logout(request)
    messages.success(request, _("You have been signed out."))
    return redirect(settings.LOGOUT_REDIRECT_URL)


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["keystone_session"] = keystone.get_stored_session(self.request)
        return context
