import os
import uuid
from io import StringIO
from unittest.mock import patch

import responses
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.backends.signed_cookies import SessionStore
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, TestCase, override_settings

from accounts.backends import KeystoneBackend
from accounts.management.commands.seed_demo import demo_user_id
from accounts.tests.support import add_password_auth

UserModel = get_user_model()


def _seed() -> None:
    call_command("seed_demo", stdout=StringIO())


@override_settings(
    KEYSTONE_STAFF_ROLES=["admin"],
    KEYSTONE_SUPERUSER_ROLES=["admin"],
    KEYSTONE_ROLE_MAP={},
)
class SeedDemoCommandTests(TestCase):
    def test_creates_deterministic_users_groups_and_flags(self) -> None:
        _seed()

        admin = UserModel.objects.get(username="admin")
        member = UserModel.objects.get(username="member")
        self.assertEqual(admin.pk, uuid.uuid5(uuid.NAMESPACE_DNS, "tikloud-fake-user:admin"))
        self.assertEqual(member.pk, demo_user_id("member"))
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertFalse(admin.has_usable_password())
        self.assertTrue(admin.is_active)
        self.assertEqual(
            set(admin.groups.values_list("name", flat=True)),
            {"admin", "member"},
        )
        self.assertEqual(set(member.groups.values_list("name", flat=True)), {"member"})
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"admin", "member"},
        )

    def test_is_idempotent(self) -> None:
        _seed()
        first_ids = dict(UserModel.objects.values_list("username", "id"))
        first_group_count = Group.objects.count()

        _seed()

        self.assertEqual(dict(UserModel.objects.values_list("username", "id")), first_ids)
        self.assertEqual(Group.objects.count(), first_group_count)
        self.assertEqual(UserModel.objects.count(), 2)

    @override_settings(
        KEYSTONE_ROLE_MAP={"member": ["Readers", "Support"], "admin": ["Operators"]},
    )
    def test_creates_configured_role_groups_and_maps_membership(self) -> None:
        _seed()

        admin = UserModel.objects.get(username="admin")
        member = UserModel.objects.get(username="member")
        self.assertEqual(
            set(admin.groups.values_list("name", flat=True)),
            {"Operators", "Readers", "Support"},
        )
        self.assertEqual(
            set(member.groups.values_list("name", flat=True)),
            {"Readers", "Support"},
        )
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"Operators", "Readers", "Support"},
        )

    @responses.activate
    def test_fake_keystone_login_updates_the_seeded_records(self) -> None:
        _seed()
        backend = KeystoneBackend()
        request = RequestFactory().post("/accounts/login/")
        request.session = SessionStore()
        add_password_auth(
            username="admin",
            user_id=str(demo_user_id("admin")),
            roles=("admin", "member"),
        )

        user = backend.authenticate(request, username="admin", password="password")

        assert user is not None
        self.assertEqual(user.pk, demo_user_id("admin"))
        self.assertFalse(user.has_usable_password())
        self.assertEqual(UserModel.objects.filter(username="admin").count(), 1)
        self.assertEqual(UserModel.objects.count(), 2)

    def test_refuses_production_settings(self) -> None:
        with (
            patch.dict(os.environ, {"DJANGO_SETTINGS_MODULE": "config.settings.production"}),
            self.assertRaises(CommandError),
        ):
            _seed()
