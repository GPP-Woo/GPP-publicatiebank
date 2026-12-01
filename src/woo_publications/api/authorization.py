from django.utils.translation import gettext_lazy as _

from rest_framework import exceptions
from rest_framework.authentication import (
    TokenAuthentication as _TokenAuthentication,
    get_authorization_header,
)
from rest_framework.request import Request

from .models import Application, hash_token


class TokenAuthentication(_TokenAuthentication):
    """
    Token authentication where a non-blank ``Authorization`` header is never anonymous.

    Only an absent or blank header returns ``None``. Any other header authenticates a
    valid ``Token`` key or raises
    :class:`~rest_framework.exceptions.AuthenticationFailed`, so a header with another
    scheme (``Bearer``, ``Basic``) can't hold a key holder's slot at the reverse proxy
    and then be served as anonymous.
    """

    def authenticate(self, request: Request) -> tuple[None, Application] | None:
        if not get_authorization_header(request).strip():
            return None

        result = super().authenticate(request)
        if result is None:
            # a non-blank header that is not a valid Token key: another scheme,
            # malformed credentials, … Never anonymous.
            raise exceptions.AuthenticationFailed(_("Invalid authorization header."))

        return result

    def authenticate_credentials(self, key):
        try:
            token = Application.objects.get(token=hash_token(key))
        except Application.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed(_("Invalid token.")) from exc

        return (None, token)
