from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APISimpleTestCase

from woo_publications.api.tests.test_tools import api_reverse


class APIschemaGenerationTests(APISimpleTestCase):
    def test_schema_endpoint(self):
        # kitchensink test - request the API schema which should process all (custom)
        # hooks and extensions
        with self.subTest("Test application API"):
            url = api_reverse("application:schema-json-application")

            response = self.client.get(url)

            self.assertEqual(response.status_code, status.HTTP_200_OK)

        with self.subTest("Test reuse API"):
            url = api_reverse("reuse:schema-json-reuse")

            response = self.client.get(url)

            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_tags_get_automatically_included_schema(self):
        application_schema = self.client.get(
            reverse("application:schema-json-application")
        ).json()
        reuse_schema = self.client.get(reverse("reuse:schema-json-reuse")).json()

        self.assertIsNotNone(application_schema["tags"])
        self.assertIsNotNone(reuse_schema["tags"])
        self.assertNotEqual(application_schema["tags"], reuse_schema["tags"])
