from typing import Final

from django.http import HttpResponseNotModified, StreamingHttpResponse
from django.utils.http import content_disposition_header
from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.request import Request

from woo_publications.api.exceptions import BadGateway, Conflict
from woo_publications.contrib.documents_api.client import get_client
from woo_publications.logging.api_tools import AuditTrailViewSetMixin
from woo_publications.logging.service import (
    audit_api_download,
    extract_audit_parameters,
)

from ..models import Document

"""Responses of the download action, shared by the application and reuse API."""
DOWNLOAD_RESPONSES: Final[dict[int | tuple[int, str], OpenApiResponse]] = {
    (status.HTTP_200_OK, "application/octet-stream"): OpenApiResponse(
        description=_("The binary file contents."),
        response=bytes,
    ),
    status.HTTP_304_NOT_MODIFIED: OpenApiResponse(
        description=_(
            "Not modified - the content still matches an ETag from `If-None-Match`."
        ),
    ),
    status.HTTP_409_CONFLICT: OpenApiResponse(
        description=_("Conflict - the document is not (yet) available for download."),
    ),
    status.HTTP_502_BAD_GATEWAY: OpenApiResponse(
        description=_("Bad gateway - failure to stream content."),
    ),
}


class DocumentDownloadMixin:
    @extend_schema(
        summary=_("Download the binary file contents"),
        description=_(
            "Download the binary content of the document. The endpoint does not return "
            "JSON data, but instead the file content is streamed.\n\n"
            "You can only download the content of files that are completely uploaded "
            "in the upstream API."
        ),
        responses=DOWNLOAD_RESPONSES,
        parameters=[
            OpenApiParameter(
                name="Content-Length",
                type=str,
                location=OpenApiParameter.HEADER,
                description=_("Total size in bytes of the download."),
                response=[200],
            ),
            OpenApiParameter(
                name="Content-Disposition",
                type=str,
                location=OpenApiParameter.HEADER,
                description=_(
                    "Marks the file as attachment and includes the filename."
                ),
                response=[200],
            ),
            OpenApiParameter(
                name="ETag",
                type=str,
                location=OpenApiParameter.HEADER,
                required=True,
                description=_(
                    "Entity tag of this version of the document. It changes whenever "
                    "the content changes."
                ),
                response=[200],
            ),
            OpenApiParameter(
                name="Cache-Control",
                type=str,
                location=OpenApiParameter.HEADER,
                description=_("`public, must-revalidate, max-age=0`"),
                response=[200, 304],
            ),
            OpenApiParameter(
                name="If-None-Match",
                type=str,
                location=OpenApiParameter.HEADER,
                required=False,
                description=_(
                    "ETags from earlier downloads of this document. If the content "
                    "still matches one of them, the response is 304 Not Modified "
                    "without a body; otherwise it is 200 with the content.\n\n"
                ),
                examples=[
                    OpenApiExample(
                        value='"a8f3c91d7e2b6045f9a1d83c6b7e204f"',
                        name="Singular ETags",
                    ),
                    OpenApiExample(
                        value=(
                            '"4d92e7a1c8f3056b2e9d41a7f6c8305b", '
                            '"b7e1d4c9038a62f5d1b9e740c6a3285f"'
                        ),
                        name="Multiple ETags",
                    ),
                ],
            ),
        ],
    )
    @action(detail=True, methods=["get"], url_name="download")
    def download(
        self, request: Request, *args, **kwargs
    ) -> StreamingHttpResponse | HttpResponseNotModified:
        document = self.get_object()  # pyright: ignore[reportAttributeAccessIssue]
        assert isinstance(document, Document)

        if not document.upload_complete:
            raise Conflict(detail=_("The document upload is not yet completed."))

        assert document.document_service is not None, (
            "Document must exist in upstream API"
        )

        with get_client(document.document_service) as client:
            upstream_response, streaming_content = client.download_document(
                uuid=document.document_uuid,
                etags=request.headers.get("If-None-Match", ""),
            )

        # forward the upstream validator, if any; a 304 must repeat it (RFC 9110 15.4.5)
        etag_header = (
            {
                "ETag": etag,
                "Cache-Control": "public, must-revalidate, max-age=0",
            }
            if (etag := upstream_response.headers.get("ETag"))
            else {"Cache-Control": "public, must-revalidate"}
        )

        if upstream_response.status_code == status.HTTP_304_NOT_MODIFIED:
            return HttpResponseNotModified(headers=etag_header)

        if upstream_response.status_code != status.HTTP_200_OK:
            raise BadGateway(detail=_("Could not download from the upstream."))

        content_type = (
            "application/octet-stream"
            if document.bestandsformaat == "unknown"
            else document.bestandsformaat
        )

        response = StreamingHttpResponse(
            streaming_content,
            content_type=content_type,
            headers={
                "Content-Length": upstream_response.headers.get(
                    "Content-Length", str(document.bestandsomvang)
                ),
                "Content-Disposition": content_disposition_header(
                    as_attachment=True,
                    filename=document.bestandsnaam,
                ),
                # nginx-specific header that prevents files being buffered, instead
                # they will be sent synchronously to the nginx client.
                "X-Accel-Buffering": "no",
                **etag_header,
            },
        )

        # TODO: remove this check when Audit logging is enabled
        #   for the reuse and application API
        if isinstance(self, AuditTrailViewSetMixin):
            user_id, user_repr, remarks = extract_audit_parameters(request)
            audit_api_download(
                content_object=document,
                user_id=user_id,
                user_display=user_repr,
                remarks=remarks,
            )

        return response
