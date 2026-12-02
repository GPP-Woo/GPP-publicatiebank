from datetime import date

from django.urls import reverse

from freezegun.api import freeze_time
from rest_framework import status
from rest_framework.test import APITestCase

from .factories import TokenAuthFactory

TODAY = date(2026, 12, 2)
"The local date at the frozen instant, which is still 1 December in UTC."


@freeze_time("2026-12-01T23:30:00Z")
class LastUsedTests(APITestCase):
    def test_valid_key_is_stamped(self):
        application = TokenAuthFactory.create(
            read_permission=True, reuse_api_access=True
        )

        response = self.client.get(
            reverse("reuse:publication-list"),
            headers={"Authorization": f"Token {application.raw_token}"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        application.refresh_from_db()
        self.assertEqual(application.last_used_on, TODAY)

    def test_unknown_key_stamps_nothing(self):
        # a fix that stamps on every attempt passes the other tests
        application = TokenAuthFactory.create(
            read_permission=True, reuse_api_access=True
        )

        response = self.client.get(
            reverse("reuse:publication-list"),
            headers={"Authorization": "Token does-not-exist"},
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        application.refresh_from_db()
        self.assertIsNone(application.last_used_on)

    def test_expired_key_is_stamped(self):
        # use is counted at authentication, so after a rotation the Beheerder sees a
        # client that still sends the old key
        application = TokenAuthFactory.create(
            read_permission=True, reuse_api_access=True, expire_date=TODAY
        )

        response = self.client.get(
            reverse("reuse:publication-list"),
            headers={"Authorization": f"Token {application.raw_token}"},
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        application.refresh_from_db()
        self.assertEqual(application.last_used_on, TODAY)
