from datetime import date

from django.db import IntegrityError
from django.test import TestCase

from parametrize.parametrize import parametrize

from ..models import Application

YESTERDAY, TODAY, TOMORROW = date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3)


class ApplicationModelTestCase(TestCase):
    def test_unique_token(self):
        Application.objects.create(token="<TOKEN>")

        with self.assertRaisesMessage(
            IntegrityError,
            'duplicate key value violates unique constraint "unique_token"'
            "\nDETAIL:  Key (token)=(<TOKEN>) already exists.",
        ):
            Application.objects.create(token="<TOKEN>")

    def test_allow_creating_multiple_objects_with_blank_token(self):
        Application.objects.create()
        Application.objects.create()


class RecordUseTests(TestCase):
    # ``loaded`` is what the request read during authentication, ``stored`` what the
    # row holds now, possibly written by another request since: loaded <= stored.
    # A call depends only on those two, so these cases cover every interleaving.
    @parametrize(
        "loaded,stored,expected,queries",
        [
            (None, None, TODAY, 1),  # never used
            (None, YESTERDAY, TODAY, 1),
            (None, TODAY, TODAY, 1),  # another request wrote first
            (None, TOMORROW, TOMORROW, 1),  # another pod is past midnight: no way back
            (YESTERDAY, YESTERDAY, TODAY, 1),  # first request of the day
            (YESTERDAY, TODAY, TODAY, 1),
            (YESTERDAY, TOMORROW, TOMORROW, 1),
            (TODAY, TODAY, TODAY, 0),  # the rest of the day: no query
            (TODAY, TOMORROW, TOMORROW, 0),
            (TOMORROW, TOMORROW, TOMORROW, 0),
        ],
    )
    def test_record_use(
        self,
        loaded: date | None,
        stored: date | None,
        expected: date,
        queries: int,
    ):
        application = Application.objects.create(last_used_on=stored)
        # a fix that stamps every row passes the assertions on ``application``
        bystander = Application.objects.create()
        last_modified = application.last_modified
        application.last_used_on = loaded

        with self.assertNumQueries(queries):
            application.record_use(TODAY)
        # the instance holds the new date now, so a second call doesn't query
        with self.assertNumQueries(0):
            application.record_use(TODAY)

        application.refresh_from_db()
        bystander.refresh_from_db()
        self.assertEqual(application.last_used_on, expected)
        self.assertIsNone(bystander.last_used_on)
        self.assertEqual(application.last_modified, last_modified)
