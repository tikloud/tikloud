import logging
from datetime import UTC, datetime

import requests
import responses
from django.test import SimpleTestCase, override_settings

from accounts import keystone
from accounts.tests.support import (
    add_password_auth,
    add_token_validation,
    auth_url,
    token_body,
)


@override_settings(KEYSTONE_AUTH_URL="https://keystone.example.com/v3")
class KeystoneAuthenticateTests(SimpleTestCase):
    @responses.activate
    def test_successful_password_authentication(self) -> None:
        add_password_auth(roles=("member", "admin"))

        session = keystone.authenticate("alice", "correct horse")

        self.assertEqual(session.user_id, "3f2504e0-4f89-11d3-9a0c-0305e82c3301")
        self.assertEqual(session.username, "alice")
        self.assertEqual(session.user_domain_id, "default")
        self.assertEqual(session.user_domain_name, "Default")
        self.assertEqual(session.project_name, "demo")
        self.assertEqual(session.roles, frozenset({"member", "admin"}))
        self.assertEqual(session.token, "sekr1t-token-value")
        self.assertEqual(session.expires_at.tzinfo, UTC)

    @responses.activate
    def test_password_is_sent_but_never_returned(self) -> None:
        add_password_auth()

        session = keystone.authenticate("alice", "correct horse")

        raw_body = responses.calls[0].request.body
        if isinstance(raw_body, bytes):
            body = raw_body.decode()
        else:
            body = raw_body if isinstance(raw_body, str) else ""
        self.assertIn("correct horse", body)
        self.assertNotIn("correct horse", session.token)

    @responses.activate
    def test_trailing_slash_on_auth_url_is_normalized(self) -> None:
        add_password_auth()

        with override_settings(KEYSTONE_AUTH_URL="https://keystone.example.com/v3/"):
            keystone.authenticate("alice", "password")

        self.assertEqual(responses.calls[0].request.url, auth_url())

    @responses.activate
    def test_invalid_credentials_raise_invalid_credentials(self) -> None:
        responses.add(responses.POST, auth_url(), status=401, json={"error": "bad"})

        with self.assertRaises(keystone.InvalidCredentials):
            keystone.authenticate("alice", "wrong")

    @responses.activate
    def test_connection_error_raises_unavailable(self) -> None:
        responses.add(
            responses.POST,
            auth_url(),
            body=requests.exceptions.ConnectTimeout("timed out"),
        )

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.authenticate("alice", "password")

    @responses.activate
    def test_server_error_raises_unavailable(self) -> None:
        responses.add(responses.POST, auth_url(), status=503, json={"error": "down"})

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.authenticate("alice", "password")

    def test_missing_configuration_raises_unavailable(self) -> None:
        with (
            override_settings(KEYSTONE_AUTH_URL=""),
            self.assertRaises(keystone.KeystoneUnavailable),
        ):
            keystone.authenticate("alice", "password")

    @responses.activate
    def test_token_and_password_never_appear_in_logs(self) -> None:
        add_password_auth()

        with self.assertLogs(level=logging.DEBUG) as captured:
            logging.getLogger("keystoneauth.session").setLevel(logging.DEBUG)
            try:
                keystone.authenticate("alice", "correct horse")
            finally:
                logging.getLogger("keystoneauth.session").setLevel(logging.WARNING)

        output = "\n".join(captured.output)
        self.assertNotIn("correct horse", output)
        self.assertNotIn("sekr1t-token-value", output)


@override_settings(KEYSTONE_AUTH_URL="https://keystone.example.com/v3")
class KeystoneValidationTests(SimpleTestCase):
    @responses.activate
    def test_validate_token_success(self) -> None:
        add_token_validation(roles=("member", "reader"), catalog=True)

        session = keystone.validate_token("sekr1t-token-value")

        self.assertEqual(session.user_id, "3f2504e0-4f89-11d3-9a0c-0305e82c3301")
        self.assertEqual(session.roles, frozenset({"member", "reader"}))
        self.assertIn("token", responses.calls[0].request.headers["X-Auth-Token"])
        self.assertEqual(responses.calls[0].request.method, "GET")

    @responses.activate
    def test_validate_token_401_is_invalid(self) -> None:
        responses.add(responses.GET, auth_url(), status=401)

        with self.assertRaises(keystone.InvalidCredentials):
            keystone.validate_token("revoked")

    @responses.activate
    def test_validate_token_404_is_invalid(self) -> None:
        responses.add(responses.GET, auth_url(), status=404)

        with self.assertRaises(keystone.InvalidCredentials):
            keystone.validate_token("unknown")

    @responses.activate
    def test_validate_token_500_is_unavailable(self) -> None:
        responses.add(responses.GET, auth_url(), status=500)

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_connection_error_is_unavailable(self) -> None:
        responses.add(
            responses.GET,
            auth_url(),
            body=requests.exceptions.ConnectionError("no route"),
        )

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_invalid_json_is_unavailable(self) -> None:
        responses.add(responses.GET, auth_url(), status=200, body="not json")

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_without_token_body_is_unavailable(self) -> None:
        responses.add(responses.GET, auth_url(), status=200, json={"unexpected": True})

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_without_user_id_is_unavailable(self) -> None:
        body = token_body()
        del body["token"]["user"]["id"]
        responses.add(responses.GET, auth_url(), status=200, json=body)

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_without_expiry_is_unavailable(self) -> None:
        body = token_body()
        del body["token"]["expires_at"]
        responses.add(responses.GET, auth_url(), status=200, json=body)

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_validate_token_with_invalid_expiry_is_unavailable(self) -> None:
        responses.add(
            responses.GET,
            auth_url(),
            status=200,
            json=token_body(expires_at="not-a-date"),
        )

        with self.assertRaises(keystone.KeystoneUnavailable):
            keystone.validate_token("token")

    @responses.activate
    def test_roles_with_missing_names_are_ignored(self) -> None:
        body = token_body()
        body["token"]["roles"] = [{"id": "no-name"}, "junk", {"name": ""}, {"name": "member"}]
        responses.add(responses.GET, auth_url(), status=200, json=body)

        session = keystone.validate_token("token")

        self.assertEqual(session.roles, frozenset({"member"}))

    def test_validate_token_without_configuration_is_unavailable(self) -> None:
        with (
            override_settings(KEYSTONE_AUTH_URL=""),
            self.assertRaises(keystone.KeystoneUnavailable),
        ):
            keystone.validate_token("token")


@override_settings(KEYSTONE_AUTH_URL="https://keystone.example.com/v3")
class KeystoneRevokeTests(SimpleTestCase):
    @responses.activate
    def test_revoke_token_sends_delete(self) -> None:
        responses.add(responses.DELETE, auth_url(), status=204)

        self.assertTrue(keystone.revoke_token("sekr1t-token-value"))

        request = responses.calls[0].request
        self.assertEqual(request.method, "DELETE")
        self.assertEqual(request.headers["X-Subject-Token"], "sekr1t-token-value")
        self.assertEqual(request.headers["X-Auth-Token"], "sekr1t-token-value")

    @responses.activate
    def test_revoke_404_is_ignored(self) -> None:
        responses.add(responses.DELETE, auth_url(), status=404)

        self.assertTrue(keystone.revoke_token("already-gone"))

    @responses.activate
    def test_revoke_server_error_is_logged_and_ignored(self) -> None:
        responses.add(responses.DELETE, auth_url(), status=500)

        self.assertFalse(keystone.revoke_token("token"))

    def test_revoke_without_token_is_a_noop(self) -> None:
        self.assertFalse(keystone.revoke_token(""))

    @responses.activate
    def test_revoke_connection_error_is_ignored(self) -> None:
        responses.add(
            responses.DELETE,
            auth_url(),
            body=requests.exceptions.ConnectionError("down"),
        )

        self.assertFalse(keystone.revoke_token("token"))


class KeystoneSessionSerializationTests(SimpleTestCase):
    def _session(self) -> keystone.KeystoneSession:
        return keystone.KeystoneSession(
            token="token",
            user_id="3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            username="alice",
            user_domain_id="default",
            user_domain_name="Default",
            email="alice@example.com",
            display_name="Alice",
            project_id="project",
            project_name="demo",
            roles=frozenset({"member", "admin"}),
            expires_at=datetime(2099, 1, 1, tzinfo=UTC),
            validated_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    def test_round_trip(self) -> None:
        original = self._session()

        restored = keystone.session_from_dict(keystone.session_to_dict(original))

        self.assertEqual(restored, original)

    def test_round_trip_is_json_safe(self) -> None:
        import json

        payload = keystone.session_to_dict(self._session())

        self.assertEqual(json.loads(json.dumps(payload))["roles"], ["admin", "member"])

    def test_missing_or_invalid_data_returns_none(self) -> None:
        self.assertIsNone(keystone.session_from_dict(None))
        self.assertIsNone(keystone.session_from_dict({}))
        self.assertIsNone(keystone.session_from_dict({"token": "token", "expires_at": "nope"}))

    def test_expiry_and_revalidation_helpers(self) -> None:
        session = self._session()
        now = datetime(2099, 1, 1, tzinfo=UTC)

        self.assertTrue(session.is_expired(now))
        self.assertTrue(session.needs_revalidation(datetime(2026, 1, 1, 0, 6, tzinfo=UTC)))
