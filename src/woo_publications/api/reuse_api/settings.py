from django.conf import settings
from django.utils.translation import gettext_lazy as _

custom_settings = {
    "TITLE": "GPP Publications - Reuse API",
    "DESCRIPTION": _("TODO"),
    "SERVERS": [{"url": "/hergebruik/api/v1"}],
    "VERSION": settings.REUSE_API_VERSION,
    # the key is optional: without one, the global configuration decides (#529)
    "SECURITY": [{}],
}
