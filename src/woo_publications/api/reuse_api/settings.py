from django.conf import settings
from django.utils.translation import gettext_lazy as _

custom_settings = {
    "TITLE": "GPP Publications - Reuse API",
    "DESCRIPTION": _(
        """
## Documentation

The GPP-Publications reuse API gives read access to the published
information: publications, their documents and the metadata that describes
them. This API documentation contains two logical 'domains'.

### Domains

**Metadata**

Publications and their related documents must have certain metadata attached
to them. The metadata endpoints allow client applications to retrieve it.

* [Organisations](#tag/Organisaties): known government organisations, such
  as municipalities, provinces...
* [Information categories](#tag/Informatiecategorieen): the prescribed
  categories for the [DiWoo](https://standaarden.overheid.nl/diwoo/metadata)
  standard, optionally extended with organization-specific categories.

**Publications**

* [Publications](#tag/Publicaties): a publication is a logical unit of
  information to be made public. It may contain one or more documents.
  Metadata is typically attached to a publication rather than the contained
  documents.
* [Documents](#tag/Documenten): the actual files/documents that are being
  made public. Downloads support conditional requests: send the `ETag` of
  an earlier download in `If-None-Match`, and if the file hasn't changed
  you get `304 Not Modified` without the content.
* [Topics](#tag/Onderwerpen): socially relevant issues that several
  publications are linked to.

### Authentication

**API key**

Every request needs an API key, unless the organisation that publishes here
allows requests without one. Request a key from that organisation. A key
may have an expiry date.

Once you have an API key, ensure every request has the necessary header:

    Authorization: Token my-example-api-key

Replace `my-example-api-key` with your actual API key.

Without a key, leave the `Authorization` header out. Any value other than
`Token` with a valid key gets `401 Unauthorized`, also when requests
without a key are allowed: an unknown or expired key, or another scheme
such as `Bearer`.

### Limits

Requests with an API key are limited per key, requests without one per IP
address. Both limits are set per installation, usually higher for a key.

Over the limit, you get `429 Too Many Requests`.

When the server is busy, it may serve the organisation's own applications
first, then requests with a key. Other requests get
`503 Service Unavailable`.

Both come with a `Retry-After` header: the number of seconds to wait.
"""
    ),
    "SERVERS": [{"url": "/hergebruik/api/v1"}],
    "VERSION": settings.REUSE_API_VERSION,
    # the key is optional: without one, the global configuration decides (#529)
    "SECURITY": [{}],
}
