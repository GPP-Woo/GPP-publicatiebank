from typing import Any, assert_never

from rest_framework import status
from rest_framework.test import APIClient

from woo_publications.config.models import GlobalConfiguration
from woo_publications.typing import JSONObject

from ..constants import ApiOptions
from .factories import TokenAuthFactory

AUDIT_HEADERS = {
    "AUDIT_USER_REPRESENTATION": "username",
    "AUDIT_USER_ID": "id",
    "AUDIT_REMARKS": "remark",
}


class APIKeyUnAuthorizedMixin:
    client: APIClient

    def setUp(self):
        super().setUp()  # pyright: ignore[reportAttributeAccessIssue]
        self.addCleanup(GlobalConfiguration.clear_cache)  # pyright: ignore[reportAttributeAccessIssue]

    def assertWrongApiKeyProhibitsGetEndpointAccess(
        self, url, api_access_granted: ApiOptions = ApiOptions.application
    ):
        no_permission_token = TokenAuthFactory.create(
            permissions=[], full_api_access=True
        ).raw_token
        write_token = TokenAuthFactory.create(
            write_permission=True, full_api_access=True
        ).raw_token

        match api_access_granted:
            case ApiOptions.application:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, reuse_api_access=True
                ).raw_token
            case ApiOptions.reuse:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, application_api_access=True
                ).raw_token
            case _:
                assert_never(api_access_granted)

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "no token given"
        ):
            response = self.client.get(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "none existing token"
        ):
            response = self.client.get(
                url, headers={"Authorization": "Token broken", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with no permission"
        ):
            response = self.client.get(
                url,
                headers={
                    "Authorization": f"Token {no_permission_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong permission"
        ):
            response = self.client.get(
                url, headers={"Authorization": f"Token {write_token}", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong api access"
        ):
            response = self.client.get(
                url,
                headers={
                    "Authorization": f"Token {wrong_api_access_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

    def assertWrongApiKeyProhibitsPostEndpointAccess(
        self, url, api_access_granted: ApiOptions = ApiOptions.application
    ):
        no_permission_token = TokenAuthFactory.create(
            permissions=[], full_api_access=True
        ).raw_token
        read_token = TokenAuthFactory.create(
            read_permission=True, full_api_access=True
        ).raw_token

        match api_access_granted:
            case ApiOptions.application:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, reuse_api_access=True
                ).raw_token
            case ApiOptions.reuse:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, application_api_access=True
                ).raw_token
            case _:
                assert_never(api_access_granted)

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "no token given"
        ):
            response = self.client.post(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "none existing token"
        ):
            response = self.client.post(
                url, headers={"Authorization": "Token broken", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with no permission"
        ):
            response = self.client.post(
                url,
                headers={
                    "Authorization": f"Token {no_permission_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong permission"
        ):
            response = self.client.post(
                url, headers={"Authorization": f"Token {read_token}", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong api access"
        ):
            response = self.client.post(
                url,
                headers={
                    "Authorization": f"Token {wrong_api_access_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

    def assertWrongApiKeyProhibitsPatchEndpointAccess(
        self, url, api_access_granted: ApiOptions = ApiOptions.application
    ):
        no_permission_token = TokenAuthFactory.create(
            permissions=[], full_api_access=True
        ).raw_token
        read_token = TokenAuthFactory.create(
            read_permission=True, full_api_access=True
        ).raw_token

        match api_access_granted:
            case ApiOptions.application:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, reuse_api_access=True
                ).raw_token
            case ApiOptions.reuse:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, application_api_access=True
                ).raw_token
            case _:
                assert_never(api_access_granted)

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "no token given"
        ):
            response = self.client.patch(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "none existing token"
        ):
            response = self.client.patch(
                url, headers={"Authorization": "Token broken", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with no permission"
        ):
            response = self.client.patch(
                url,
                headers={
                    "Authorization": f"Token {no_permission_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong permission"
        ):
            response = self.client.patch(
                url, headers={"Authorization": f"Token {read_token}", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong api access"
        ):
            response = self.client.patch(
                url,
                headers={
                    "Authorization": f"Token {wrong_api_access_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

    def assertWrongApiKeyProhibitsPutEndpointAccess(
        self, url, api_access_granted: ApiOptions = ApiOptions.application
    ):
        no_permission_token = TokenAuthFactory.create(
            permissions=[], full_api_access=True
        ).raw_token
        read_token = TokenAuthFactory.create(
            read_permission=True, full_api_access=True
        ).raw_token

        match api_access_granted:
            case ApiOptions.application:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, reuse_api_access=True
                ).raw_token
            case ApiOptions.reuse:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, application_api_access=True
                ).raw_token
            case _:
                assert_never(api_access_granted)

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "no token given"
        ):
            response = self.client.put(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "none existing token"
        ):
            response = self.client.put(
                url, headers={"Authorization": "Token broken", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with no permission"
        ):
            response = self.client.put(
                url,
                headers={
                    "Authorization": f"Token {no_permission_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong permission"
        ):
            response = self.client.put(
                url, headers={"Authorization": f"Token {read_token}", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong api access"
        ):
            response = self.client.put(
                url,
                headers={
                    "Authorization": f"Token {wrong_api_access_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

    def assertWrongApiKeyProhibitsDeleteEndpointAccess(
        self, url, api_access_granted: ApiOptions = ApiOptions.application
    ):
        no_permission_token = TokenAuthFactory.create(
            permissions=[], full_api_access=True
        ).raw_token
        read_token = TokenAuthFactory.create(
            read_permission=True, full_api_access=True
        ).raw_token

        match api_access_granted:
            case ApiOptions.application:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, reuse_api_access=True
                ).raw_token
            case ApiOptions.reuse:
                wrong_api_access_token = TokenAuthFactory.create(
                    read_write_permission=True, application_api_access=True
                ).raw_token
            case _:
                assert_never(api_access_granted)

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "no token given"
        ):
            response = self.client.delete(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "none existing token"
        ):
            response = self.client.delete(
                url, headers={"Authorization": "Token broken", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with no permission"
        ):
            response = self.client.delete(
                url,
                headers={
                    "Authorization": f"Token {no_permission_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong permission"
        ):
            response = self.client.delete(
                url, headers={"Authorization": f"Token {read_token}", **AUDIT_HEADERS}
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "token with wrong api access"
        ):
            response = self.client.delete(
                url,
                headers={
                    "Authorization": f"Token {wrong_api_access_token}",
                    **AUDIT_HEADERS,
                },
            )
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_403_FORBIDDEN
            )

    def assertAnonymousUserAccess(self, url: str, allowed_access: bool = False):
        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "anonymous user access disabled"
        ):
            response = self.client.get(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )

        GlobalConfiguration.objects.update_or_create(
            pk=GlobalConfiguration.singleton_instance_id,
            defaults={
                "allow_anonymous_for_reuse": True,
            },
        )

        with self.subTest(  # pyright: ignore[reportAttributeAccessIssue]
            "anonymous user access enabled"
        ):
            response = self.client.get(url, headers=AUDIT_HEADERS)
            self.assertEqual(  # pyright: ignore[reportAttributeAccessIssue]
                response.status_code,
                status.HTTP_200_OK if allowed_access else status.HTTP_401_UNAUTHORIZED,
            )


class APITestCaseMixin:
    def assertItemInResults(
        self,
        results: list[JSONObject],
        key: str,
        value: Any,
        count: int | None = None,
    ) -> None:
        """
        Custom assert to validate if value of key is in api results.
        """
        try:
            values: list[Any] = [result[key] for result in results]
        except KeyError as exc:
            raise self.failureException(  # pyright: ignore [reportAttributeAccessIssue]
                f"Key '{key}' not found in the given results."
            ) from exc

        items_found: int = values.count(value)

        if count:
            self.assertEqual(  # pyright: ignore [reportAttributeAccessIssue]
                items_found, count
            )

        else:
            self.assertTrue(  # pyright: ignore [reportAttributeAccessIssue]
                items_found >= 1
            )


class TokenAuthMixin:
    client: APIClient

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()  # pyright: ignore[reportAttributeAccessIssue]

        cls.token_auth = TokenAuthFactory.create(
            read_write_permission=True, full_api_access=True
        )

    def setUp(self):
        super().setUp()  # pyright: ignore[reportAttributeAccessIssue]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token_auth.raw_token}")
