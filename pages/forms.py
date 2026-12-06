"""Forms for the public marketing site."""

from __future__ import annotations

from django import forms
from django.utils.translation import gettext_lazy as _


class WaitlistForm(forms.Form):
    """Collect an email address with explicit consent and a spam honeypot."""

    email = forms.EmailField(
        label=_("Email address"),
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "class": "input input-bordered w-full",
                "autocomplete": "email",
                "placeholder": "you@example.com",
                "required": True,
            }
        ),
    )
    consent = forms.BooleanField(
        label=_("I agree to the privacy notice."),
        required=True,
        error_messages={
            "required": _("Please accept the privacy notice to join the waitlist."),
        },
        widget=forms.CheckboxInput(attrs={"class": "checkbox checkbox-sm"}),
    )
    # Visually hidden field. Bots that fill every input are silently ignored.
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "tabindex": "-1",
                "autocomplete": "off",
                "aria-hidden": "true",
            }
        ),
    )

    def clean_email(self) -> str:
        return str(self.cleaned_data["email"]).strip().lower()
