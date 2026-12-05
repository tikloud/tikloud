"""factory_boy factories for the accounts test suite.

These live under ``accounts/tests`` on purpose: they are test-only helpers and
are never imported by the application or shipped in a deployment.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.auth.models import Group
from factory.declarations import Sequence
from factory.django import DjangoModelFactory
from factory.helpers import post_generation

from accounts.models import User


class UserFactory(DjangoModelFactory[User]):
    """Create a Keystone-shaped local user with an unusable password."""

    username = Sequence(lambda n: f"user{n}")  # type: ignore[no-untyped-call]
    domain_id = "default"
    domain_name = settings.KEYSTONE_USER_DOMAIN
    email = Sequence(lambda n: f"user{n}@example.com")  # type: ignore[no-untyped-call]
    display_name = Sequence(lambda n: f"Example User {n}")  # type: ignore[no-untyped-call]
    is_active = True
    is_staff = False
    is_superuser = False

    class Meta:
        model = User
        skip_postgeneration_save = True

    @post_generation  # type: ignore[untyped-decorator]
    def password(user: User, create: bool, extracted: Any, **kwargs: Any) -> None:
        """Always mirror Keystone: local users never get a usable password."""
        user.set_unusable_password()
        if create:
            user.save(update_fields=["password"])


class GroupFactory(DjangoModelFactory[Group]):
    """Create a local group mirroring a Keystone role."""

    name = Sequence(lambda n: f"group-{n}")  # type: ignore[no-untyped-call]

    class Meta:
        model = Group
        skip_postgeneration_save = True
