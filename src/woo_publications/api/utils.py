import re
from collections.abc import Mapping

from django.conf import settings
from django.urls import reverse

from djangorestframework_camel_case.util import (
    underscore_to_camel as _underscore_to_camel,
)

from woo_publications.api.constants import ApiOptions

RE_UNDERSCORE = re.compile(r"[a-z]_[a-z]")


def underscore_to_camel[T: str | int](input_: T) -> T:
    """
    Convert a string from under_score to camelCase.
    """
    if not isinstance(input_, str):
        return input_

    return re.sub(RE_UNDERSCORE, _underscore_to_camel, input_)


def api_reverse(viewname: str, *, kwargs: Mapping[str, object] | None = None) -> str:
    """
    Reverse an API URL, in the API's default version unless ``kwargs`` has one.
    """
    url_kwargs = dict(kwargs or {})
    if not url_kwargs.get("version"):
        match viewname.partition(":")[0]:
            case ApiOptions.application:
                url_kwargs["version"] = settings.API_DEFAULT_VERSION
            case ApiOptions.reuse:
                url_kwargs["version"] = settings.REUSE_API_DEFAULT_VERSION
            case _:
                raise ValueError("Not a valid API url.")
    return reverse(viewname, kwargs=url_kwargs)
