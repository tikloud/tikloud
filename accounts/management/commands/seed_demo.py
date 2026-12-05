"""Seed deterministic demo users and role groups.

This is a development convenience, not a deployment step. The UUIDs match the
development-only Keystone server in ``scripts/fake_keystone.py`` so a fake
Keystone login refreshes the same local rows instead of creating duplicates.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterable
from typing import Any

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User

# Demo usernames and the Keystone roles the fake server returns for them.
DEMO_USERS: dict[str, tuple[str, ...]] = {
    "admin": ("admin", "member"),
    "member": ("member",),
}


def demo_user_id(username: str) -> uuid.UUID:
    """Return the UUID ``scripts/fake_keystone.py`` uses for ``username``."""
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"tikloud-fake-user:{username}")


def mapped_group_names(roles: Iterable[str]) -> list[str]:
    """Translate Keystone roles to local group names with ``KEYSTONE_ROLE_MAP``."""
    mapping = settings.KEYSTONE_ROLE_MAP
    names: set[str] = set()
    for role in roles:
        names.update(mapping.get(role, [role]))
    return sorted(names)


def configured_group_names() -> set[str]:
    """Return every local group the demo roles and role configuration mention."""
    roles: set[str] = set(DEMO_USERS)
    for demo_roles in DEMO_USERS.values():
        roles.update(demo_roles)
    roles.update(settings.KEYSTONE_STAFF_ROLES)
    roles.update(settings.KEYSTONE_SUPERUSER_ROLES)
    roles.update(settings.KEYSTONE_ROLE_MAP)

    names = set(mapped_group_names(roles))
    for mapped in settings.KEYSTONE_ROLE_MAP.values():
        names.update(mapped)
    return names


class Command(BaseCommand):
    help = "Create deterministic demo users and role groups for local development."

    def handle(self, *args: Any, **options: Any) -> str:
        if os.environ.get("DJANGO_SETTINGS_MODULE", "").endswith(".production"):
            raise CommandError(
                "seed_demo is a development convenience and must not run with production settings."
            )

        groups = {
            name: Group.objects.get_or_create(name=name)[0]
            for name in sorted(configured_group_names())
        }

        created_count = 0
        updated_count = 0
        for username, roles in DEMO_USERS.items():
            role_set = set(roles)
            user, created = User.objects.update_or_create(
                id=demo_user_id(username),
                defaults={
                    "username": username,
                    "domain_id": "default",
                    "domain_name": settings.KEYSTONE_USER_DOMAIN,
                    "email": f"{username}@example.com",
                    "display_name": f"{username.title()} (demo)",
                    "is_active": True,
                    "is_staff": bool(role_set & set(settings.KEYSTONE_STAFF_ROLES)),
                    "is_superuser": bool(role_set & set(settings.KEYSTONE_SUPERUSER_ROLES)),
                },
            )
            if user.has_usable_password():
                user.set_unusable_password()
                user.save(update_fields=["password"])
            user.groups.set(groups[name] for name in mapped_group_names(roles))

            if created:
                created_count += 1
            else:
                updated_count += 1

        message = (
            f"Seeded {len(groups)} role groups, created {created_count} demo users, "
            f"updated {updated_count}."
        )
        self.stdout.write(self.style.SUCCESS(message))
        return message
