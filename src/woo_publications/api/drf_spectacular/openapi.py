from drf_spectacular.openapi import AutoSchema as DRFAutoSchema

from woo_publications.api.permissions import ReuseTokenAuthPermission
from woo_publications.config.models import GlobalConfiguration


class AutoSchema(DRFAutoSchema):
    def get_auth(self):
        auth = super().get_auth()

        config = GlobalConfiguration.get_solo()

        # Adds empty auth if anonymous users are enabled for the Reuse API
        if (
            config.allow_anonymous_for_reuse
            and ReuseTokenAuthPermission in self.view.permission_classes
        ):
            auth.append({})

        return auth
