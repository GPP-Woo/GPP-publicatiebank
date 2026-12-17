import re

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


def api_reverse(*args, **kwargs):
    kwargs.setdefault("kwargs", {})

    if not kwargs["kwargs"].get("version"):
        url = next(iter(args), "")

        if url.startswith(ApiOptions.application):
            kwargs["kwargs"]["version"] = settings.API_DEFAULT_VERSION
        elif url.startswith(ApiOptions.reuse):
            kwargs["kwargs"]["version"] = settings.REUSE_API_DEFAULT_VERSION
        else:
            raise Exception("Not a valid API url.")

    return reverse(*args, **kwargs)
