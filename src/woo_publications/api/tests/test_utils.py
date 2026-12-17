from django.test import TestCase
from django.urls import reverse

from ..utils import api_reverse, underscore_to_camel


class UnderscoreToCamelTests(TestCase):
    def test_single_word_does_not_get_manipulated(self):
        result = underscore_to_camel("single")

        self.assertEqual(result, "single")

    def test_multiple_words_get_manipulated(self):
        result = underscore_to_camel("multiple_words_get_manipulated")

        self.assertEqual(
            result,
            "multipleWordsGetManipulated",
        )

    def test_double_underscore_gets_ignored(self):
        result = underscore_to_camel("first_set__second_set")

        self.assertEqual(result, "firstSet__secondSet")

    def test_int_gets_ignored(self):
        result = underscore_to_camel(123_123_123)

        self.assertEqual(result, 123_123_123)


class ApiReverseTestCase(TestCase):
    def test_no_version(self):
        with self.subTest("reuse"):
            self.assertEqual(
                api_reverse("reuse:api-root"),
                reverse(
                    "reuse:api-root",
                    kwargs={"version": "v1"},
                ),
            )

        with self.subTest("application"):
            self.assertEqual(
                api_reverse("application:api-root"),
                reverse("application:api-root", kwargs={"version": "v3"}),
            )

        with self.subTest("application") and self.assertRaisesMessage(
            Exception, "Not a valid API url."
        ):
            api_reverse("root")

    def test_with_version(self):
        with self.subTest("reuse"):
            self.assertEqual(
                api_reverse("reuse:api-root", kwargs={"version": "v1"}),
                reverse(
                    "reuse:api-root",
                    kwargs={"version": "v1"},
                ),
            )
