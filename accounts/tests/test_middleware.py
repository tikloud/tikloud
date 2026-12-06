from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import responses
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts import keystone
from accounts.tests.support import (
    ALICE_ID,
    TOKEN,
    add_password_auth,
    add_token_validation,
    auth_url,
)

User = get_user_model()


def _keystone_session(
    *, expires_at: datetime | None = None, validated_at: datetime | None = None
) -> keystone.KeystoneSession:
    now = timezone.now()
    return keystone.KeystoneSession(
        token=TOKEN,
        user_id=ALICE_ID,
        username="alice",
        user_domain_id="default",
        user_domain_name="Default",
        email="",
        display_name="alice",
        project_id=None,
        project_name="demo",
        roles=frozenset({"member"}),
        expires_at=expires_at or now + timedelta(hours=1),
        validated_at=validated_at or now,
    )


@override_settings(KEYSTONE_VALIDATE_INTERVAL=300)
class KeystoneSessionMiddlewareTests(TestCase):
    def _login(self) -> None:
        add_password_auth()
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "pw"}
        )
        assert response.status_code == 302

    def _set_session(
        self, *, expires_at: datetime | None = None, validated_at: datetime | None = None
    ) -> None:
        session = self.client.session
        session[keystone.SESSION_KEY] = keystone.session_to_dict(
            _keystone_session(expires_at=expires_at, validated_at=validated_at)
        )
        session.save()

    @responses.activate
    def test_expired_token_logs_out_and_redirects(self) -> None:
        self._login()
        self._set_session(expires_at=timezone.now() - timedelta(seconds=1))

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("accounts:login")))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual([call.request.method for call in responses.calls], ["POST"])

    @responses.activate
    def test_expired_token_on_login_page_redirects_without_next(self) -> None:
        self._login()
        self._set_session(expires_at=timezone.now() - timedelta(seconds=1))

        response = self.client.get(reverse("accounts:login"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("accounts:login"))

    @responses.activate
    def test_redirect_preserves_next_path(self) -> None:
        self._login()
        self._set_session(expires_at=timezone.now() - timedelta(seconds=1))

        response = self.client.get(reverse("accounts:profile") + "?tab=security")

        query = parse_qs(urlparse(response["Location"]).query)
        self.assertEqual(query["next"], [reverse("accounts:profile") + "?tab=security"])

    @responses.activate
    def test_recent_validation_does_not_call_keystone(self) -> None:
        self._login()
        self._set_session(validated_at=timezone.now())

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([call.request.method for call in responses.calls], ["POST"])

    @responses.activate
    def test_due_revalidation_calls_keystone_and_updates_session(self) -> None:
        self._login()
        self._set_session(validated_at=timezone.now() - timedelta(minutes=10))
        add_token_validation()

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([call.request.method for call in responses.calls], ["POST", "GET"])
        stored = keystone.session_from_dict(self.client.session[keystone.SESSION_KEY])
        assert stored is not None
        self.assertGreater(stored.validated_at, timezone.now() - timedelta(minutes=1))

    @responses.activate
    def test_invalid_token_logs_out(self) -> None:
        self._login()
        self._set_session(validated_at=timezone.now() - timedelta(minutes=10))
        responses.add(responses.GET, auth_url(), status=401)

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("accounts:login")))
        self.assertNotIn("_auth_user_id", self.client.session)

    @responses.activate
    def test_revoked_token_with_404_logs_out(self) -> None:
        self._login()
        self._set_session(validated_at=timezone.now() - timedelta(minutes=10))
        responses.add(responses.GET, auth_url(), status=404)

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("accounts:login")))
        self.assertNotIn("_auth_user_id", self.client.session)

    @responses.activate
    def test_unavailable_keystone_keeps_session_and_warns(self) -> None:
        self._login()
        self._set_session(validated_at=timezone.now() - timedelta(minutes=10))
        responses.add(responses.GET, auth_url(), status=503)

        with self.assertLogs("accounts.middleware", level="WARNING") as captured:
            response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertIn("keeping the session", "\n".join(captured.output))

    def test_session_without_keystone_token_is_left_alone(self) -> None:
        user = User.objects.create_user(username="alice", domain_id="default")
        self.client.force_login(user, backend="accounts.backends.KeystoneBackend")

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_requests_pass_through(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertEqual(response.status_code, 200)

    @responses.activate
    def test_token_expiry_check_does_not_log_the_token(self) -> None:
        self._login()
        self._set_session(expires_at=timezone.now() - timedelta(seconds=1))

        with self.assertLogs("accounts.middleware", level="INFO") as captured:
            self.client.get(reverse("accounts:profile"))

        self.assertIn("ending the session", "\n".join(captured.output))
        self.assertNotIn(TOKEN, "\n".join(captured.output))
