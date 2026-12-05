import uuid

import responses
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.tests.factories import UserFactory
from accounts.tests.support import ALICE_ID, add_password_auth, auth_url

User = get_user_model()


class AdminAccessTests(TestCase):
    def test_staff_user_can_load_admin_index(self) -> None:
        user = User.objects.create_user(username="staff", domain_id="default", is_staff=True)
        self.client.force_login(user, backend="accounts.backends.KeystoneBackend")

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)

    def test_non_staff_user_is_redirected_from_admin(self) -> None:
        user = User.objects.create_user(username="alice", domain_id="default")
        self.client.force_login(user, backend="accounts.backends.KeystoneBackend")

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("admin:login")))


@override_settings(KEYSTONE_STAFF_ROLES=["admin"], KEYSTONE_SUPERUSER_ROLES=["admin"])
class AdminLoginTests(TestCase):
    @responses.activate
    def test_admin_login_uses_keystone_and_role_mapping(self) -> None:
        add_password_auth(username="admin", roles=("admin",))

        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "admin",
                "password": "pw",
                "next": reverse("admin:index"),
            },
        )

        self.assertRedirects(response, reverse("admin:index"))
        user = User.objects.get(username="admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    @responses.activate
    def test_admin_login_rejects_non_staff(self) -> None:
        add_password_auth(roles=("member",))

        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "alice",
                "password": "pw",
                "next": reverse("admin:index"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "staff account")
        self.assertFalse(User.objects.filter(username="alice", is_staff=True).exists())

    @responses.activate
    def test_admin_login_shows_keystone_outage(self) -> None:
        responses.add(responses.POST, auth_url(), status=503)

        response = self.client.post(
            reverse("admin:login"),
            {"username": "admin", "password": "pw"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "identity service cannot be reached")


@override_settings(KEYSTONE_STAFF_ROLES=["admin"], KEYSTONE_SUPERUSER_ROLES=["admin"])
class AdminRoleRefreshTests(TestCase):
    @responses.activate
    def test_admin_access_follows_keystone_roles_across_relogin(self) -> None:
        UserFactory.create(id=uuid.UUID(ALICE_ID), username="alice")
        add_password_auth(username="alice", roles=("admin",))

        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )

        self.assertRedirects(response, settings.LOGIN_REDIRECT_URL)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

        self.client.logout()
        add_password_auth(username="alice", roles=("member",))
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )

        self.assertRedirects(response, settings.LOGIN_REDIRECT_URL)
        denied = self.client.get(reverse("admin:index"))
        self.assertEqual(denied.status_code, 302)
        self.assertTrue(denied["Location"].startswith(reverse("admin:login")))


class UserAdminTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_superuser(username="root", domain_id="default")
        self.client.force_login(self.admin, backend="accounts.backends.KeystoneBackend")

    def test_user_changelist_loads_without_add_button(self) -> None:
        response = self.client.get(reverse("admin:accounts_user_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Add user")

    def test_user_change_form_has_no_password_fields(self) -> None:
        user = User.objects.create_user(username="alice", domain_id="default")

        response = self.client.get(reverse("admin:accounts_user_change", args=[user.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alice")
        self.assertNotContains(response, "Change password")
