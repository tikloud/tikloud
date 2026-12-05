from datetime import UTC, datetime

import responses
from django.contrib.sessions.backends.signed_cookies import SessionStore
from django.test import RequestFactory, SimpleTestCase, override_settings

from accounts import keystone, openstack
from accounts.tests.support import TOKEN, token_body


@override_settings(KEYSTONE_AUTH_URL="https://keystone.example.com/v3")
class DownstreamOpenStackTests(SimpleTestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        self.request = self.factory.get("/")
        self.request.session = SessionStore()
        self.request.session[keystone.SESSION_KEY] = keystone.session_to_dict(
            keystone.KeystoneSession(
                token=TOKEN,
                user_id="3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                username="alice",
                user_domain_id="default",
                user_domain_name="Default",
                email="",
                display_name="alice",
                project_id="project",
                project_name="demo",
                roles=frozenset({"member"}),
                expires_at=datetime(2099, 1, 1, tzinfo=UTC),
                validated_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        )

    def _add_token_exchange(self) -> None:
        responses.add(
            responses.POST,
            "https://keystone.example.com/v3/auth/tokens",
            json=token_body(catalog=True),
            status=201,
            headers={"X-Subject-Token": TOKEN},
        )

    def test_requires_a_stored_keystone_session(self) -> None:
        self.request.session = SessionStore()

        with self.assertRaises(openstack.OpenStackError):
            openstack.get_service_session(self.request)

    @responses.activate
    def test_resolves_public_endpoint_from_catalog(self) -> None:
        self._add_token_exchange()

        endpoint = openstack.get_endpoint(self.request, "compute")

        self.assertEqual(endpoint, "https://compute.example.com/v2.1")

    @responses.activate
    def test_interface_and_region_overrides(self) -> None:
        self._add_token_exchange()

        endpoint = openstack.get_endpoint(
            self.request, "compute", interface="internal", region="RegionOne"
        )

        self.assertEqual(endpoint, "https://compute.internal.example.com/v2.1")

    @responses.activate
    def test_missing_service_raises(self) -> None:
        self._add_token_exchange()

        with self.assertRaises(openstack.OpenStackError):
            openstack.get_endpoint(self.request, "not-a-service")

    @responses.activate
    def test_request_sends_the_user_token_downstream(self) -> None:
        self._add_token_exchange()
        responses.add(
            responses.GET,
            "https://compute.example.com/v2.1/servers",
            json={"servers": []},
            status=200,
        )

        response = openstack.request(self.request, "GET", "compute", "/servers")

        self.assertEqual(response.status_code, 200)
        service_call = responses.calls[-1].request
        self.assertEqual(service_call.method, "GET")
        self.assertEqual(service_call.url, "https://compute.example.com/v2.1/servers")
        self.assertEqual(service_call.headers["X-Auth-Token"], TOKEN)
