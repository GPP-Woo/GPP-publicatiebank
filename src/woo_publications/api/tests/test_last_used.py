from datetime import date

from freezegun.api import freeze_time
from parametrize.parametrize import parametrize
from rest_framework import status
from rest_framework.test import APITestCase

from woo_publications.api.tests.test_tools import api_reverse

from ..constants import ApiOptions, PermissionOptions
from ..models import Application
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
            api_reverse("reuse:publication-list"),
            headers={"Authorization": f"Token {application.raw_token}"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        application.refresh_from_db()
        self.assertEqual(application.last_used_on, TODAY)

    def test_unknown_key_stamps_nothing(self):
        # a fix that stamps every key on any request passes the other tests
        TokenAuthFactory.create(read_permission=True, reuse_api_access=True)

        response = self.client.get(
            api_reverse("reuse:publication-list"),
            headers={"Authorization": "Token does-not-exist"},
        )

        # refused at authentication, not before it, or nothing below is checked
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            list(Application.objects.values_list("last_used_on", flat=True)), [None]
        )

    @parametrize(
        "permission,api,expire_date,status_code",
        [
            # expired
            (PermissionOptions.read, ApiOptions.reuse, TODAY, 401),
            # no access to this API
            (PermissionOptions.read, ApiOptions.application, None, 403),
            # no read permission
            (PermissionOptions.write, ApiOptions.reuse, None, 403),
        ],
    )
    def test_refused_key_is_stamped(
        self,
        permission: PermissionOptions,
        api: ApiOptions,
        expire_date: date | None,
        status_code: int,
    ):
        # use is counted at authentication, so after a rotation the Beheerder sees a
        # client that still sends the old key
        application = TokenAuthFactory.create(
            permissions=[permission], api_access=[api], expire_date=expire_date
        )

        response = self.client.get(
            api_reverse("reuse:publication-list"),
            headers={"Authorization": f"Token {application.raw_token}"},
        )

        self.assertEqual(response.status_code, status_code)
        application.refresh_from_db()
        self.assertEqual(application.last_used_on, TODAY)
