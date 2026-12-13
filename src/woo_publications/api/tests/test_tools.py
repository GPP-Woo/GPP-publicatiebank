from django.conf import settings
from django.urls import reverse

from woo_publications.api.constants import ApiOptions


def api_reverse(*args, **kwargs):
    kwargs.setdefault("kwargs", {})

    if not kwargs["kwargs"].get("version"):
        url = next(iter(args), "")

        if url.startswith(ApiOptions.application):
            kwargs["kwargs"]["version"] = settings.API_DEFAULT_VERSION
        elif url.startswith(ApiOptions.reuse):
            kwargs["kwargs"]["version"] = settings.REUSE_API_DEFAULT_VERSION
        else:
            raise Exception("Not a valid API url")

    return reverse(*args, **kwargs)
