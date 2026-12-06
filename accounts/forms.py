"""Authentication forms that surface Keystone outages without leaking identity."""

from __future__ import annotations

from typing import Any

from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.views.decorators.debug import sensitive_variables

from . import keystone

UNAVAILABLE_MESSAGE = _(
    "Sign-in is temporarily unavailable because the identity service cannot be "
    "reached. Please try again shortly."
)


class _KeystoneCleanMixin:
    """Run authentication and translate Keystone outages into form errors."""

    request: Any
    user_cache: Any
    cleaned_data: dict[str, Any]
    error_messages: dict[str, Any]

    @sensitive_variables()
    def clean(self) -> dict[str, Any]:
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")

        if username is not None and password:
            try:
                self.user_cache = authenticate(self.request, username=username, password=password)
            except keystone.KeystoneUnavailable:
                raise ValidationError(
                    self.error_messages["unavailable"],
                    code="keystone_unavailable",
                ) from None
            if self.user_cache is None:
                raise self.get_invalid_login_error()  # type: ignore[attr-defined]
            self.confirm_login_allowed(self.user_cache)  # type: ignore[attr-defined]

        return self.cleaned_data


class KeystoneAuthenticationForm(_KeystoneCleanMixin, AuthenticationForm):
    """Application login form backed only by Keystone."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "unavailable": UNAVAILABLE_MESSAGE,
    }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "class": "input w-full",
                "autocomplete": "username",
            }
        )
        self.fields["password"].widget.attrs.update(
            {
                "class": "input w-full",
                "autocomplete": "current-password",
            }
        )


class KeystoneAdminAuthenticationForm(_KeystoneCleanMixin, AdminAuthenticationForm):
    """Admin login form with the same Keystone failure handling."""

    error_messages = {
        **AdminAuthenticationForm.error_messages,
        "unavailable": UNAVAILABLE_MESSAGE,
    }
