from collections.abc import Iterator
from typing import Final
from uuid import uuid4

from django.test import RequestFactory, tag
from django.urls import URLPattern
from django.urls.resolvers import RoutePattern

from hypothesis import example, given, strategies as st
from hypothesis.extra.django import TestCase
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework.test import APITestCase

from woo_publications.api.reuse_api.urls import router
from woo_publications.api.tests.test_tools import api_reverse

from ..authorization import TokenAuthentication
from ..models import Application
from .factories import TokenAuthFactory

request_factory = RequestFactory()

ASCII_WHITESPACE: Final[str] = " \t\n\r\v\f"
r"""The whitespace DRF's ``bytes.split()`` and nginx's ``\s`` agree on.

``str.split()`` also splits on ``\xa0``, ``\x1c`` and others, so it is the wrong oracle.
"""

header_values: Final[st.SearchStrategy[str]] = st.text(
    st.characters(max_codepoint=0xFF)
)
"Every ``Authorization`` value a client can send: WSGI decodes headers as latin-1."


def is_blank(header: str | None) -> bool:
    return header is None or header.strip(ASCII_WHITESPACE) == ""


def authenticate(header: str | None) -> tuple[None, Application] | None:
    headers = {} if header is None else {"Authorization": header}
    # django-stubs gives HttpRequest a no-argument __new__ that pyright prefers over
    # DRF's Request.__init__; at runtime this is how DRF wraps every request
    # so ignoring the annotation
    request = Request(request_factory.get("/", headers=headers))  # pyright: ignore[reportCallIssue]
    return TokenAuthentication().authenticate(request)


def reuse_endpoints() -> Iterator[tuple[str, str]]:
    """
    Yield ``(url name, url)`` for every route of the reuse API viewsets.

    Detail routes get a random UUID: authentication runs before the object lookup.
    """
    for pattern in router.urls:
        assert isinstance(pattern, URLPattern)
        assert isinstance(pattern.pattern, RoutePattern)
        assert pattern.name is not None
        # DRF's API root view isn't one of ours
        if not pattern.callback.__module__.startswith("woo_publications"):
            continue

        kwargs = {name: uuid4() for name in pattern.pattern.converters}
        yield pattern.name, api_reverse(f"reuse:{pattern.name}", kwargs=kwargs)


class TokenAuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.application = TokenAuthFactory.create(
            read_permission=True, reuse_api_access=True
        )

    @tag("hypothesis")
    @given(header=st.none() | st.text(st.sampled_from(ASCII_WHITESPACE)))
    @example(header=None)  # no header: anonymous
    def test_blank_header_is_anonymous(self, header: str | None):
        self.assertIsNone(authenticate(header))

    @tag("hypothesis")
    @given(header=header_values.filter(lambda header: not is_blank(header)))
    @example(header="Bearer junk")  # another scheme must not escape the anonymous slot
    @example(header="Token not-a-real-key")  # an unknown key is refused, not anonymous
    @example(header="\xa0")  # NBSP: blank to str.split(), not to DRF or nginx
    def test_non_blank_header_never_falls_back_to_anonymous(self, header: str):
        with self.assertRaises(AuthenticationFailed):
            authenticate(header)

    def test_valid_key_authenticates(self):
        # a class that refuses every header passes the test above; this catches it
        self.assertEqual(
            authenticate(f"Token {self.application.raw_token}"),
            (None, self.application),
        )


class ReuseAPIAuthenticationTests(APITestCase):
    def test_other_scheme_fails_authentication(self):
        for name, url in reuse_endpoints():
            with self.subTest(name):
                response = self.client.get(
                    url, headers={"Authorization": "Bearer junk"}
                )

                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
                # not "not_authenticated": that would mean it was served as anonymous
                self.assertEqual(response.data["detail"].code, "authentication_failed")

    def test_other_scheme_fails_authentication_on_the_schema(self):
        # The schema is public, but on the reuse host a junk header still claims a key
        # holder's slot, and generating the schema is the costliest anonymous request.
        response = self.client.get(
            api_reverse("reuse:schema-json-reuse"),
            headers={"Authorization": "Bearer junk"},
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["detail"].code, "authentication_failed")

    def test_schema_stays_public(self):
        # a schema view that refuses every request passes the test above; this
        # catches it
        response = self.client.get(api_reverse("reuse:schema-json-reuse"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
