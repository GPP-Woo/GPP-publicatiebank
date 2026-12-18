from django.conf import settings
from django.utils.translation import gettext_lazy as _

custom_settings = {
    "TITLE": "GPP Publications - Reuse API",
    "DESCRIPTION": _(
        """
## Documentation

The GPP-Publications reuse API allows the public to scrape publicly available
information regarding publications and documents. This API is only available
for those who gained access via API tokens unless the government agency has
granted access without authorization. This API also gives away priority to the main API
to ensure the publicly accessible data remains up-to-date. This API has limited usage
and those with Keys are allowed to have more access per second, minute, hour or day.
This API documentation contains two logical 'domains'.

### Domains

**Metadata**

Publications and their related documents must have certain metadata attached
to them. The metadata endpoints allow client applications to retrieve said
available metadata.

* [Organisations](#tag/Organisaties): known government organisations, such
  as municipalities, provices...
* [Information categories](#tag/Informatiecategorieen): the prescribed
  categories for the [DiWoo](https://standaarden.overheid.nl/diwoo/metadata)
  standard, optionally extended with organization-specific categories.

**Publications**

* [Publications](#tag/Publicaties): a publication is a logical unit of
  information to be made public. It may contain one or more documents.
  Metadata is typically attached to a publication rather than the contained
  documents.
* [Documents](#tag/Documenten): the actual files/documents that are being
  made public. These documents may be downloaded with version control via ETags.

### Authentication

**API key**

The API endpoints require authentication, for which you need an API key. API
keys are managed by the government agency and needs to be requested. These API tokens
may have an expire date.

Once you have an API key, ensure every request has the necessary header:

    Authorization: Token my-example-api-key

Replace `my-example-api-key` with your actual API key.

The API endpoints may be fully publicly available, when this is the case you do not
need any API key to gain access, but those with API keys have priority and is granted
more access per second, minute, hour or day depending how the access is set up. Also
those with keys gain priority while resolving their calls. So if you seek to gain
better access you should request access via key.
"""
    ),
    "SERVERS": [{"url": "/hergebruik/api/v1"}],
    "VERSION": settings.REUSE_API_VERSION,
    # the key is optional: without one, the global configuration decides (#529)
    "SECURITY": [{}],
}
