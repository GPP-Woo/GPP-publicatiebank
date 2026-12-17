from django.test import TestCase
from django.urls import reverse

from woo_publications.api.utils import api_reverse


class IndexTests(TestCase):
    def test_index_page_loads_without_errors(self):
        root_url = reverse("root")

        response = self.client.get(root_url)

        self.assertEqual(response.status_code, 200)


class APIIndexTests(TestCase):
    def test_application_index_links(self):
        response = self.client.get(reverse("index-application"))

        self.assertContains(response, 'href="/api/v3/docs/"')
        self.assertContains(response, 'href="/api/v3/openapi.json"')

    def test_reuse_index_links(self):
        response = self.client.get(reverse("index-reuse"))

        self.assertContains(response, 'href="/hergebruik/api/v1/docs/"')
        self.assertContains(response, 'href="/hergebruik/api/v1/openapi.json"')

    def test_application_docs_redirect(self):
        response = self.client.get("/api/docs/")

        self.assertRedirects(
            response, api_reverse("application:schema-redoc-application")
        )

    def test_reuse_docs_redirect(self):
        response = self.client.get("/hergebruik/api/docs/")

        self.assertRedirects(response, api_reverse("reuse:schema-redoc-reuse"))
