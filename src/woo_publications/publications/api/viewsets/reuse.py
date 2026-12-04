from typing import assert_never

from django.contrib.postgres.expressions import ArraySubquery
from django.db.models import OuterRef
from django.utils.translation import gettext_lazy as _

import structlog
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound

from woo_publications.api.exceptions import Gone
from woo_publications.api.pagination import CursorPagination
from woo_publications.api.permissions import ReuseTokenAuthPermission
from woo_publications.api.throttling import AnonRateThrottle, ReuseRateThrottle

from ...constants import PublicationStatusOptions
from ...models import (
    Document,
    Publication,
    Topic,
)
from ..filters import LastModifiedFilterSet
from ..mixins import DOWNLOAD_RESPONSES, DocumentDownloadMixin
from ..serializers.document import (
    DocumentReuseSerializer,
)
from ..serializers.publication import (
    PublicationReuseSerializer,
)
from ..serializers.topic import (
    TopicReuseSerializer,
)

logger = structlog.stdlib.get_logger(__name__)


@extend_schema(tags=["Documenten"])
@extend_schema_view(
    list=extend_schema(
        summary=_("All available documents."),
        description=_("Returns a paginated result list of existing documents."),
    ),
    retrieve=extend_schema(
        summary=_("Retrieve a specific document."),
        description=_("Retrieve a specific document."),
    ),
    download=extend_schema(
        responses={
            **DOWNLOAD_RESPONSES,
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description=_(
                    "Not found - the document does not exist or is not published."
                ),
            ),
            status.HTTP_410_GONE: OpenApiResponse(
                description=_("Gone - the document has been revoked."),
            ),
        },
    ),
)
class DocumentViewSet(
    DocumentDownloadMixin,
    viewsets.ReadOnlyModelViewSet,
):
    queryset = Document.objects.filter(
        publicatiestatus=PublicationStatusOptions.published,
        publicatie__publicatiestatus=PublicationStatusOptions.published,
        upload_complete=True,
    ).order_by("-pk")
    serializer_class = DocumentReuseSerializer
    permission_classes = (ReuseTokenAuthPermission,)
    throttle_classes = (ReuseRateThrottle, AnonRateThrottle)
    filterset_class = LastModifiedFilterSet
    pagination_class = CursorPagination
    lookup_field = "uuid"
    lookup_value_converter = "uuid"

    def get_queryset(self):
        if self.action == "download":
            return Document.objects.filter(upload_complete=True)

        return super().get_queryset()

    def get_object(self):
        document = super().get_object()

        if self.action == "download":
            # The Reuse API's download endpoint may only work with Published Documents
            # ensure that we raise the appropriate errors for the other 2 document
            # statuses:
            # Concept - 404 Not Found
            # Revoked - 410 Gone
            match document.publicatiestatus:
                case PublicationStatusOptions.published:
                    pass
                case PublicationStatusOptions.concept:
                    raise NotFound()
                case PublicationStatusOptions.revoked:
                    raise Gone(detail=_("Document has been revoked."))
                case ever:  # pragma: no cover
                    assert_never(ever)

        return document


@extend_schema(tags=["Publicaties"])
@extend_schema_view(
    list=extend_schema(
        summary=_("All available publications."),
        description=_("Returns a paginated result list of existing publications."),
    ),
    retrieve=extend_schema(
        summary=_("Retrieve a specific publication."),
        description=_("Retrieve a specific publication."),
    ),
)
class PublicationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Publication.objects.prefetch_related("publicationidentifier_set")
        .annotate(
            published_topic_uuids=ArraySubquery(
                Topic.objects.filter(
                    publication__pk=OuterRef("pk"),
                    publicatiestatus=PublicationStatusOptions.published,
                )
                .order_by("pk")
                .values("uuid")
            )
        )
        .filter(publicatiestatus=PublicationStatusOptions.published)
        .order_by("-pk")
    )
    serializer_class = PublicationReuseSerializer
    permission_classes = (ReuseTokenAuthPermission,)
    throttle_classes = (ReuseRateThrottle, AnonRateThrottle)
    filterset_class = LastModifiedFilterSet
    pagination_class = CursorPagination
    lookup_field = "uuid"
    lookup_value_converter = "uuid"


@extend_schema(tags=["Onderwerpen"])
@extend_schema_view(
    list=extend_schema(
        summary=_("All available topics."),
        description=_("Returns a paginated result list of existing topics."),
    ),
    retrieve=extend_schema(
        summary=_("Retrieve a specific topic."),
        description=_("Retrieve a specific topic."),
    ),
)
class TopicViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Topic.objects.prefetch_related("publication_set")
        .filter(publicatiestatus=PublicationStatusOptions.published)
        .prefetch_related("publication_set")
        .annotate(
            published_publication_uuids=ArraySubquery(
                Publication.objects.filter(
                    onderwerpen=OuterRef("pk"),
                    publicatiestatus=PublicationStatusOptions.published,
                )
                .order_by("pk")
                .values("uuid")
            )
        )
        .order_by("-pk")
    )
    serializer_class = TopicReuseSerializer
    permission_classes = (ReuseTokenAuthPermission,)
    throttle_classes = (ReuseRateThrottle, AnonRateThrottle)
    filterset_class = LastModifiedFilterSet
    pagination_class = CursorPagination
    lookup_field = "uuid"
    lookup_value_converter = "uuid"
