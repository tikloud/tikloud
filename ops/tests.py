from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse


class HealthzTests(TestCase):
    def test_healthz_returns_ok_without_database(self) -> None:
        with self.assertNumQueries(0):
            response = self.client.get(reverse("ops:healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_healthz_rejects_non_get(self) -> None:
        response = self.client.post(reverse("ops:healthz"))

        self.assertEqual(response.status_code, 405)


class ReadyzTests(TestCase):
    def test_readyz_returns_ok_when_database_is_reachable(self) -> None:
        response = self.client.get(reverse("ops:readyz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_readyz_returns_503_when_database_is_unreachable(self) -> None:
        with patch("ops.views.connection") as connection:
            connection.cursor.side_effect = OperationalError("database down")

            with self.assertLogs("ops.views", level="WARNING"):
                response = self.client.get(reverse("ops:readyz"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable", "database": "error"})

    def test_readyz_rejects_non_get(self) -> None:
        response = self.client.post(reverse("ops:readyz"))

        self.assertEqual(response.status_code, 405)
