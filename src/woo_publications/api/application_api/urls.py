from django.conf import settings
from django.urls import include, path, re_path
from django.views.generic.base import RedirectView

from drf_spectacular.views import (
    SpectacularJSONAPIView,
    SpectacularRedocView,
)
from rest_framework import routers

from woo_publications.accounts.api.viewsets import OrganisationUnitViewSet
from woo_publications.metadata.api.viewsets.application import (
    InformationCategoryViewSet,
    OrganisationViewSet,
    ThemeViewSet,
)
from woo_publications.publications.api.viewsets.application import (
    DocumentViewSet,
    InzageProcedureViewSet,
    PublicationViewSet,
    TopicViewSet,
)

from .settings import custom_settings

app_name = "application"

router = routers.DefaultRouter(trailing_slash=False, use_regex_path=False)
router.include_format_suffixes = False

router.register("accounts/organisatie-eenheden", OrganisationUnitViewSet)
router.register("documenten", DocumentViewSet)
router.register("informatiecategorieen", InformationCategoryViewSet)
router.register("inzageprocedure", InzageProcedureViewSet)
router.register("organisaties", OrganisationViewSet)
router.register("publicaties", PublicationViewSet)
router.register("themas", ThemeViewSet)
router.register("onderwerpen", TopicViewSet)

urlpatterns = [
    # TODO remove v2 in future release (6.0.1+)
    path(
        "docs/",
        RedirectView.as_view(pattern_name="application:schema-redoc-application"),
        {"version": settings.API_DEFAULT_VERSION},
    ),
    re_path(
        "^(?P<version>(v2|v3))/",
        include(
            [
                re_path(r"^", include(router.urls)),
                path(
                    "openapi.json",
                    SpectacularJSONAPIView.as_view(
                        schema=None,
                        urlconf="woo_publications.api.application_api.urls",
                        custom_settings=custom_settings,
                    ),
                    name="schema-json-application",
                ),
                path(
                    "docs/",
                    SpectacularRedocView.as_view(
                        url_name="application:schema-json-application"
                    ),
                    name="schema-redoc-application",
                ),
            ]
        ),
    ),
]
