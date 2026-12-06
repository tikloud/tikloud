"""Keystone-backed user model.

The local record is a cache of the identity data Keystone returns at login.
The primary key is the Keystone user UUID, which is the only stable identifier;
usernames, email addresses, and display names are mutable attributes.
"""

from __future__ import annotations

import uuid
from typing import Any, cast

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):  # type: ignore[type-arg]  # generic only in stubs
    """Manager scoped to the domain configured for Keystone authentication."""

    use_in_migrations = True

    def create_user(
        self,
        username: str,
        domain_id: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> User:
        """Create a local user record without a usable password.

        ``password`` is accepted for compatibility with Django's management
        commands but is intentionally ignored: authentication always goes
        through Keystone.
        """
        if not username:
            raise ValueError("The username must be set.")
        if not domain_id:
            raise ValueError("The domain_id must be set.")

        extra_fields.setdefault("domain_name", settings.KEYSTONE_USER_DOMAIN)
        user = self.model(username=username, domain_id=domain_id, **extra_fields)
        user.set_unusable_password()
        user.save(using=self._db)
        return cast(User, user)

    def create_superuser(
        self,
        username: str,
        domain_id: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> User:
        """Create a local superuser record for development and tests."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(username, domain_id, password, **extra_fields)

    def get_by_natural_key(self, username: str | None) -> User:
        """Look up a user by username in the configured Keystone domain."""
        try:
            return cast(
                User,
                self.get(username=username, domain_name=settings.KEYSTONE_USER_DOMAIN),
            )
        except self.model.DoesNotExist as exc:
            raise self.model.DoesNotExist(
                f"{self.model._meta.object_name} matching query does not exist."
            ) from exc


class User(AbstractBaseUser, PermissionsMixin):
    """A user mirrored from OpenStack Keystone."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=255)
    domain_id = models.CharField(max_length=64)
    domain_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    display_name = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(
        default=True,
        help_text=_("Unselect to block sign-in without deleting the Keystone identity."),
    )
    is_staff = models.BooleanField(
        default=False,
        help_text=_("Derived from Keystone roles; controls Django admin access."),
    )
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["domain_id"]

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["domain_id", "username"],
                name="unique_keystone_username_per_domain",
            ),
        ]
        ordering = ["username"]
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self) -> str:
        return self.username

    def get_full_name(self) -> str:
        return self.display_name or self.username

    def get_short_name(self) -> str:
        return self.display_name.split()[0] if self.display_name else self.username
