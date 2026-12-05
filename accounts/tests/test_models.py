import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase, override_settings

from accounts.models import User

UserModel = get_user_model()


class UserModelTests(TestCase):
    def test_default_user_model_is_accounts_user(self) -> None:
        self.assertEqual(UserModel._meta.label, "accounts.User")

    def test_primary_key_is_uuid_and_defaults(self) -> None:
        user = UserModel.objects.create_user(username="alice", domain_id="default")

        self.assertIsInstance(user.pk, uuid.UUID)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.domain_name, "Default")
        self.assertTrue(user.is_active)

    def test_create_superuser_sets_flags_but_no_password(self) -> None:
        user = UserModel.objects.create_superuser(
            username="admin", domain_id="default", password="ignored"
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertFalse(user.check_password("ignored"))

    def test_create_user_requires_username_and_domain(self) -> None:
        with self.assertRaises(ValueError):
            UserModel.objects.create_user(username="", domain_id="default")
        with self.assertRaises(ValueError):
            UserModel.objects.create_user(username="alice", domain_id="")

    def test_username_is_unique_per_domain(self) -> None:
        UserModel.objects.create_user(username="alice", domain_id="default")

        with self.assertRaises(IntegrityError):
            UserModel.objects.create_user(username="alice", domain_id="default")

    def test_same_username_allowed_in_another_domain(self) -> None:
        UserModel.objects.create_user(username="alice", domain_id="other", domain_name="Other")

        self.assertTrue(UserModel.objects.filter(username="alice").exists())

    @override_settings(KEYSTONE_USER_DOMAIN="Default")
    def test_natural_key_lookup_is_scoped_to_configured_domain(self) -> None:
        local = UserModel.objects.create_user(
            username="alice", domain_id="default", domain_name="Default"
        )
        UserModel.objects.create_user(username="alice", domain_id="other", domain_name="Other")

        self.assertEqual(UserModel.objects.get_by_natural_key("alice"), local)

    @override_settings(KEYSTONE_USER_DOMAIN="Missing")
    def test_natural_key_lookup_raises_for_missing_user(self) -> None:
        with self.assertRaises(User.DoesNotExist):
            UserModel.objects.get_by_natural_key("alice")

    def test_display_name_helpers(self) -> None:
        user = UserModel.objects.create_user(
            username="alice", domain_id="default", display_name="Alice Example"
        )

        self.assertEqual(user.get_full_name(), "Alice Example")
        self.assertEqual(user.get_short_name(), "Alice")
        self.assertEqual(str(user), "alice")
