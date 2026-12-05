from django.contrib.auth import get_user_model
from django.test import TestCase


class UserModelTests(TestCase):
    def test_default_user_model_is_accounts_user(self) -> None:
        self.assertEqual(get_user_model()._meta.label, "accounts.User")

    def test_create_user(self) -> None:
        user = get_user_model().objects.create_user(
            username="alice",
            email="alice@example.com",
            password="s3cret-pass",
        )

        self.assertEqual(user.username, "alice")
        self.assertTrue(user.check_password("s3cret-pass"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
