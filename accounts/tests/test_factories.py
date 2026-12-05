import uuid

from django.conf import settings
from django.contrib.auth.models import Group
from django.test import TestCase

from accounts.models import User
from accounts.tests.factories import GroupFactory, UserFactory


class UserFactoryTests(TestCase):
    def test_defaults_are_keystone_shaped_and_unusable(self) -> None:
        user = UserFactory.create()

        self.assertIsInstance(user.pk, uuid.UUID)
        self.assertEqual(user.domain_id, "default")
        self.assertEqual(user.domain_name, settings.KEYSTONE_USER_DOMAIN)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_staff_and_superuser_flags_can_be_overridden(self) -> None:
        user = UserFactory.create(is_staff=True, is_superuser=True)

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_password_arguments_are_ignored(self) -> None:
        user = UserFactory.create(password="not-a-real-password")

        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.check_password("not-a-real-password"))

    def test_factory_creates_unique_users_in_bulk(self) -> None:
        users = UserFactory.create_batch(2)

        self.assertEqual(len({user.pk for user in users}), 2)
        self.assertEqual(len({user.username for user in users}), 2)
        self.assertEqual(User.objects.count(), 2)


class GroupFactoryTests(TestCase):
    def test_group_factory_creates_named_groups(self) -> None:
        first = GroupFactory.create()
        second = GroupFactory.create(name="operators")

        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(second.name, "operators")
        self.assertEqual(Group.objects.count(), 2)
