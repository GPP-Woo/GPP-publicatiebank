from urllib.parse import urljoin

from django.core.management import BaseCommand

import requests

from woo_publications.api.utils import api_reverse

from ...file_processing import strip_all_files


class Command(BaseCommand):
    help = "Strip the existing documents form it's metadata and re-index them."

    def add_arguments(self, parser):
        parser.add_argument(
            "--base-url",
            action="store",
            required=True,
            help=(
                "The base url of this website (WOO-Publications) "
                "this is used to construct urls. Example: 'https://www.gpp_publications.nl'."
            ),
        )

    def handle(self, *args, **options):
        base_url = options["base_url"]

        # Check if the provided base_url is correct.
        try:
            # the schema is public; the API root needs a key
            test_url = urljoin(
                base_url, api_reverse("application:schema-json-application")
            )
            response = requests.get(test_url)
            response.raise_for_status()
        except requests.RequestException:
            self.stdout.write(
                "The provided base_url does not lead to this website.",
                self.style.ERROR,
            )
            return

        try:
            counter = strip_all_files(base_url)
        except AssertionError as err:
            assert err.args
            self.stdout.write(err.args[0], self.style.ERROR)
            return

        self.stdout.write(
            f"{counter} documents scheduled to strip their metadata.",
            self.style.SUCCESS,
        )
