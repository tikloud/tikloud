"""Models for the public marketing site."""

from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _


class WaitlistEntry(models.Model):
    """An email address collected for early-access invitations.

    Only the address, the page that submitted it, and the creation time are
    stored. IP addresses and user agents are deliberately not persisted.
    """

    email = models.EmailField(unique=True)
    source = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("waitlist entry")
        verbose_name_plural = _("waitlist entries")

    def __str__(self) -> str:
        return self.email
