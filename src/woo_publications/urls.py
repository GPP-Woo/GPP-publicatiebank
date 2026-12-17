from django.apps import apps
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path
from django.utils.translation import gettext_lazy as _
from django.views.generic.base import TemplateView

from maykin_common.api_reference.views import ComponentIndexView

handler500 = "maykin_common.views.server_error"
admin.site.enable_nav_sidebar = False
admin.site.site_header = _("GPP publications")
admin.site.site_title = _("GPP publications")
admin.site.index_title = _("GPP publications dashboard")

# URL routing

urlpatterns = [
    path("admin/", include("woo_publications.admin.urls")),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("api/", include("woo_publications.api.application_api.urls")),
    path("hergebruik/api/", include("woo_publications.api.reuse_api.urls")),
    path(
        "api/",
        ComponentIndexView.as_view(
            template_name="api_index.html",
            component="application",
            api_version=settings.API_DEFAULT_VERSION,
        ),
        name="index-application",
    ),
    path(
        "hergebruik/",
        ComponentIndexView.as_view(
            template_name="api_index.html",
            component="reuse",
            api_version=settings.REUSE_API_DEFAULT_VERSION,
        ),
        name="index-reuse",
    ),
    # Simply show the index template.
    path("", TemplateView.as_view(template_name="index.html"), name="root"),
    path("auth/oidc/", include("mozilla_django_oidc.urls")),
]

# NOTE: The staticfiles_urlpatterns also discovers static files (ie. no need to run
# collectstatic). Both the static folder and the media folder are only served via
# Django if DEBUG = True.
urlpatterns += staticfiles_urlpatterns() + static(
    settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
)

if settings.DEBUG and apps.is_installed("debug_toolbar"):  # pragma: no cover
    import debug_toolbar

    urlpatterns = [
        path("__debug__/", include(debug_toolbar.urls)),
    ] + urlpatterns

if apps.is_installed("rosetta"):  # pragma: no cover
    urlpatterns = [path("admin/rosetta/", include("rosetta.urls"))] + urlpatterns
