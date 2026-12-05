import uuid

import responses
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.backends.signed_cookies import SessionStore
from django.http import HttpRequest
from django.test import RequestFactory, TestCase, override_settings

from accounts import keystone
from accounts.backends import KeystoneBackend
from accounts.tests.factories import UserFactory
from accounts.tests.support import (
    ALICE_ID,
    TOKEN,
    add_password_auth,
    auth_url,
    token_body,
)

User = get_user_model()


class KeystoneBackendTests(TestCase):
    def setUp(self) -> None:
        self.backend = KeystoneBackend()
        self.factory = RequestFactory()

    def _request(self) -> HttpRequest:
        request = self.factory.post("/accounts/login/")
        request.session = SessionStore()
        return request

    @responses.activate
    def test_creates_user_keyed_by_keystone_uuid(self) -> None:
        add_password_auth(roles=("member", "admin"))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertEqual(user.pk, uuid.UUID(ALICE_ID))
        self.assertEqual(user.username, "alice")
        self.assertEqual(user.domain_id, "default")
        self.assertEqual(user.domain_name, "Default")
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.is_active)

    @responses.activate
    @override_settings(KEYSTONE_STAFF_ROLES=["admin"], KEYSTONE_SUPERUSER_ROLES=["admin"])
    def test_maps_staff_and_superuser_from_roles(self) -> None:
        add_password_auth(roles=("member", "admin"))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    @responses.activate
    @override_settings(KEYSTONE_STAFF_ROLES=["admin"], KEYSTONE_SUPERUSER_ROLES=["admin"])
    def test_non_admin_role_is_not_staff(self) -> None:
        add_password_auth(roles=("member",))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    @responses.activate
    def test_maps_roles_to_groups(self) -> None:
        add_password_auth(roles=("member", "reader"))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertEqual(set(user.groups.values_list("name", flat=True)), {"member", "reader"})

    @responses.activate
    @override_settings(KEYSTONE_ROLE_MAP={"member": ["Readers", "Support"]})
    def test_role_map_can_expand_one_role_to_many_groups(self) -> None:
        add_password_auth(roles=("member", "reader"))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertEqual(
            set(user.groups.values_list("name", flat=True)),
            {"Readers", "Support", "reader"},
        )
        self.assertFalse(Group.objects.filter(name="member").exists())

    @responses.activate
    @override_settings(KEYSTONE_ROLE_MAP={"member": ["Readers"]})
    def test_keystone_is_source_of_truth_for_groups(self) -> None:
        add_password_auth(roles=("member",))
        user = self.backend.authenticate(self._request(), username="alice", password="pw")
        assert user is not None
        stale = Group.objects.create(name="stale")
        user.groups.add(stale)

        add_password_auth(roles=("member",))
        updated = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert updated is not None
        self.assertEqual(set(updated.groups.values_list("name", flat=True)), {"Readers"})

    @responses.activate
    def test_existing_deactivated_user_is_not_reactivated(self) -> None:
        User.objects.create_user(
            username="alice",
            domain_id="default",
            domain_name="Default",
            is_active=False,
        )
        User.objects.filter(username="alice").update(id=uuid.UUID(ALICE_ID))
        add_password_auth(roles=("member",))

        user = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert user is not None
        self.assertFalse(user.is_active)

    @responses.activate
    @override_settings(
        KEYSTONE_STAFF_ROLES=["admin"],
        KEYSTONE_SUPERUSER_ROLES=["admin"],
    )
    def test_relogin_after_role_change_updates_groups_and_flags(self) -> None:
        UserFactory.create(id=uuid.UUID(ALICE_ID), username="alice")
        add_password_auth(roles=("member",))

        first = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert first is not None
        self.assertEqual(set(first.groups.values_list("name", flat=True)), {"member"})
        self.assertFalse(first.is_staff)

        add_password_auth(roles=("admin",))
        second = self.backend.authenticate(self._request(), username="alice", password="pw")

        assert second is not None
        self.assertEqual(set(second.groups.values_list("name", flat=True)), {"admin"})
        self.assertFalse(second.groups.filter(name="member").exists())
        self.assertTrue(second.is_staff)
        self.assertTrue(second.is_superuser)

    @responses.activate
    def test_success_stores_keystone_session(self) -> None:
        request = self._request()
        add_password_auth(roles=("member",))

        self.backend.authenticate(request, username="alice", password="pw")

        stored = keystone.get_stored_session(request)
        assert stored is not None
        self.assertEqual(stored.token, TOKEN)
        self.assertEqual(stored.roles, frozenset({"member"}))
        self.assertEqual(request.session[keystone.SESSION_KEY]["username"], "alice")

    @responses.activate
    def test_missing_credentials_return_none_without_calling_keystone(self) -> None:
        self.assertIsNone(self.backend.authenticate(self._request(), username="", password=""))
        self.assertIsNone(self.backend.authenticate(self._request(), username="alice"))
        self.assertIsNone(self.backend.authenticate(self._request(), username="alice", password=""))
        self.assertEqual(len(responses.calls), 0)

    @responses.activate
    def test_invalid_credentials_return_none(self) -> None:
        responses.add(responses.POST, auth_url(), status=401)

        self.assertIsNone(
            self.backend.authenticate(self._request(), username="alice", password="bad")
        )
        self.assertFalse(User.objects.filter(username="alice").exists())

    @responses.activate
    def test_unavailable_keystone_propagates(self) -> None:
        responses.add(responses.POST, auth_url(), status=503)

        with self.assertRaises(keystone.KeystoneUnavailable):
            self.backend.authenticate(self._request(), username="alice", password="pw")

    @responses.activate
    def test_non_uuid_user_id_is_rejected(self) -> None:
        responses.add(
            responses.POST,
            auth_url(),
            json=token_body(user_id="not-a-uuid"),
            status=201,
            headers={"X-Subject-Token": TOKEN},
        )

        self.assertIsNone(
            self.backend.authenticate(self._request(), username="alice", password="pw")
        )

    @responses.activate
    def test_no_local_password_fallback(self) -> None:
        user = User.objects.create_user(username="alice", domain_id="default")
        user.set_password("local-password")
        user.save()
        responses.add(responses.POST, auth_url(), status=401)

        self.assertIsNone(
            self.backend.authenticate(self._request(), username="alice", password="local-password")
        )

    @responses.activate
    def test_get_user_returns_active_user(self) -> None:
        add_password_auth()
        user = self.backend.authenticate(self._request(), username="alice", password="pw")
        assert user is not None

        self.assertEqual(self.backend.get_user(str(user.pk)), user)

    @responses.activate
    def test_get_user_refuses_inactive_user(self) -> None:
        add_password_auth()
        user = self.backend.authenticate(self._request(), username="alice", password="pw")
        assert user is not None
        User.objects.filter(pk=user.pk).update(is_active=False)

        self.assertIsNone(self.backend.get_user(str(user.pk)))
