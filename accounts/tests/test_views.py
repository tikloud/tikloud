import uuid

import responses
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from accounts import keystone
from accounts.tests.factories import UserFactory
from accounts.tests.support import ALICE_ID, TOKEN, add_password_auth, auth_url

User = get_user_model()


class LoginViewTests(TestCase):
    def test_login_page_renders(self) -> None:
        response = self.client.get(reverse("accounts:login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "Sign in")
        self.assertContains(response, "data-theme-menu")

    @responses.activate
    def test_successful_login_creates_user_and_stores_session(self) -> None:
        add_password_auth(roles=("member",))

        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )

        self.assertRedirects(response, reverse("pages:home"))
        user = User.objects.get()
        self.assertEqual(user.pk, uuid.UUID(ALICE_ID))
        self.assertEqual(self.client.session[keystone.SESSION_KEY]["token"], TOKEN)

    @responses.activate
    def test_login_respects_safe_next(self) -> None:
        add_password_auth()

        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "alice",
                "password": "pw",
                "next": reverse("accounts:profile"),
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))

    @responses.activate
    def test_login_rejects_open_redirect(self) -> None:
        add_password_auth()

        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "alice",
                "password": "pw",
                "next": "https://evil.example.com/steal",
            },
        )

        self.assertRedirects(response, reverse("pages:home"))
        self.assertNotIn("evil.example.com", response["Location"])

    @responses.activate
    def test_invalid_credentials_show_generic_error(self) -> None:
        responses.add(responses.POST, auth_url(), status=401)

        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a correct username and password")
        self.assertNotContains(response, "does not exist")
        self.assertFalse(User.objects.exists())

    @responses.activate
    def test_deactivated_local_user_cannot_log_in(self) -> None:
        user = UserFactory.create(id=uuid.UUID(ALICE_ID), username="alice", is_active=False)
        add_password_auth(roles=("member",))

        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This account is inactive.")
        self.assertNotIn("_auth_user_id", self.client.session)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    @responses.activate
    def test_unknown_user_and_wrong_password_are_indistinguishable(self) -> None:
        responses.add(responses.POST, auth_url(), status=401)
        first = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong"}
        )
        responses.add(responses.POST, auth_url(), status=401)
        second = self.client.post(
            reverse("accounts:login"), {"username": "nobody", "password": "wrong"}
        )

        self.assertContains(first, "Please enter a correct username and password")
        self.assertContains(second, "Please enter a correct username and password")
        self.assertNotContains(first, "does not exist")
        self.assertNotContains(second, "does not exist")

    @responses.activate
    def test_keystone_unavailable_shows_service_message(self) -> None:
        responses.add(responses.POST, auth_url(), status=503)

        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "identity service cannot be reached")
        self.assertFalse(User.objects.exists())

    @responses.activate
    @override_settings(
        AXES_ENABLED=True,
        AXES_FAILURE_LIMIT=1,
        AXES_COOLOFF_TIME=1,
        AXES_LOCKOUT_PARAMETERS=[["ip_address", "username"]],
    )
    def test_axes_locks_out_repeated_failed_logins(self) -> None:
        responses.add(responses.POST, auth_url(), status=401)
        first = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong"}
        )
        # The first failure reaches Keystone and Axes replaces the form
        # response with its lockout response once the limit is hit.
        self.assertEqual(first.status_code, 429)
        self.assertEqual(len(responses.calls), 1)

        second = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong"}
        )
        self.assertEqual(second.status_code, 429)
        # The locked-out backend short-circuits before Keystone is called.
        self.assertEqual(len(responses.calls), 1)

    def test_authenticated_user_is_redirected_from_login(self) -> None:
        user = User.objects.create_user(username="alice", domain_id="default")
        self.client.force_login(user, backend="accounts.backends.KeystoneBackend")

        response = self.client.get(reverse("accounts:login"))

        self.assertRedirects(response, reverse("pages:home"))


class LogoutViewTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(username="alice", domain_id="default")
        self.client.force_login(self.user, backend="accounts.backends.KeystoneBackend")

    def test_logout_requires_post(self) -> None:
        response = self.client.get(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 405)

    @responses.activate
    def test_logout_revokes_token_and_flushes_session(self) -> None:
        session = self.client.session
        session[keystone.SESSION_KEY] = keystone.session_to_dict(
            keystone.KeystoneSession(
                token=TOKEN,
                user_id=ALICE_ID,
                username="alice",
                user_domain_id="default",
                user_domain_name="Default",
                email="",
                display_name="alice",
                project_id=None,
                project_name=None,
                roles=frozenset({"member"}),
                expires_at=keystone._parse_datetime("2099-01-01T00:00:00Z"),
                validated_at=keystone._parse_datetime("2099-01-01T00:00:00Z"),
            )
        )
        session.save()
        responses.add(responses.DELETE, auth_url(), status=204)

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertEqual(responses.calls[0].request.method, "DELETE")
        self.assertNotIn(keystone.SESSION_KEY, self.client.session)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_enforces_csrf(self) -> None:
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user, backend="accounts.backends.KeystoneBackend")

        response = client.post(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 403)


class ProfileViewTests(TestCase):
    def test_profile_requires_login(self) -> None:
        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        location = response["Location"]
        self.assertTrue(location.startswith(reverse("accounts:login")))
        self.assertIn("next=", location)

    @override_settings(LANGUAGES=[("en", "English"), ("zh-hans", "Simplified Chinese")])
    def test_login_redirect_uses_active_language_prefix(self) -> None:
        self.addCleanup(translation.deactivate_all)

        response = self.client.get("/zh-hans/accounts/profile/")

        self.assertEqual(response.status_code, 302)
        location = response["Location"]
        self.assertTrue(location.startswith("/zh-hans/accounts/login/"))
        self.assertIn("next=", location)

    @responses.activate
    def test_profile_shows_identity_and_token_expiry_without_token(self) -> None:
        add_password_auth(roles=("member", "admin"))
        self.client.post(reverse("accounts:login"), {"username": "alice", "password": "pw"})

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alice")
        self.assertContains(response, "Default")
        self.assertContains(response, "demo")
        self.assertContains(response, "admin, member")
        self.assertContains(response, "2099-01-01")
        self.assertContains(response, "data-theme-menu")
        self.assertNotContains(response, TOKEN)
