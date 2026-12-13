import datetime
import tempfile
from datetime import date
from unittest.mock import patch

from django.test import override_settings

from freezegun import freeze_time
from rest_framework import status
from rest_framework.test import APITestCase

from woo_publications.accounts.tests.factories import OrganisationMemberFactory
from woo_publications.api.tests.mixins import TokenAuthMixin
from woo_publications.api.tests.test_tools import api_reverse
from woo_publications.constants import ArchiveNominationChoices
from woo_publications.logging.constants import Events
from woo_publications.logging.models import TimelineLogProxy
from woo_publications.metadata.tests.factories import (
    InformationCategoryFactory,
    OrganisationFactory,
)

from ..constants import LegalProcedureOptions, PublicationStatusOptions
from ..models import InzageProcedure, Publication
from .factories import (
    DocumentFactory,
    InzageProcedureFactory,
    PublicationFactory,
    TopicFactory,
)

AUDIT_HEADERS = {
    "AUDIT_USER_REPRESENTATION": "username",
    "AUDIT_USER_ID": "id",
    "AUDIT_REMARKS": "remark",
}


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class PublicationLoggingTests(TokenAuthMixin, APITestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.organisation_member = OrganisationMemberFactory.create(
            identifier=AUDIT_HEADERS["AUDIT_USER_ID"],
            naam=AUDIT_HEADERS["AUDIT_USER_REPRESENTATION"],
        )

    def test_detail_logging(self):
        assert not TimelineLogProxy.objects.exists()
        ic = InformationCategoryFactory.create()
        organisation = OrganisationFactory.create(is_actief=True)
        with freeze_time("2024-09-24T12:00:00-00:00"):
            publication = PublicationFactory.create(
                informatie_categorieen=[ic],
                eigenaar=self.organisation_member,
                publisher=organisation,
                verantwoordelijke=organisation,
                opsteller=organisation,
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
            )
        detail_url = api_reverse(
            "application:publication-detail",
            kwargs={"uuid": str(publication.uuid)},
        )

        response = self.client.get(detail_url, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.read,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "_cached_object_repr": "title one",
        }
        self.assertEqual(log.extra_data, expected_data)

    def test_create_logging(self):
        assert not TimelineLogProxy.objects.exists()
        ic = InformationCategoryFactory.create(
            bron_bewaartermijn="Selectielijst gemeenten 2020",
            selectiecategorie="22.1.1",
            archiefnominatie=ArchiveNominationChoices.retain,
            bewaartermijn=10,
            toelichting_bewaartermijn="extra data",
        )
        topic = TopicFactory.create()
        organisation = OrganisationFactory.create(is_actief=True)
        url = api_reverse("application:publication-list")
        data = {
            "informatieCategorieen": [str(ic.uuid)],
            "onderwerpen": [str(topic.uuid)],
            "publicatiestatus": PublicationStatusOptions.published,
            "publisher": str(organisation.uuid),
            "verantwoordelijke": str(organisation.uuid),
            "opsteller": str(organisation.uuid),
            "officieleTitel": "title one",
            "verkorteTitel": "one",
            "omschrijving": "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
        }

        with freeze_time("2024-09-24T12:00:00-00:00"):
            response = self.client.post(url, data, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        log = TimelineLogProxy.objects.get()
        publication = Publication.objects.get()
        expected_data = {
            "event": Events.create,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": publication.pk,
                "informatie_categorieen": [ic.pk],
                "onderwerpen": [topic.pk],
                "eigenaar": self.organisation_member.pk,
                "eigenaar_groep": None,
                "laatst_gewijzigd_datum": "2024-09-24T12:00:00Z",
                "officiele_titel": "title one",
                "omschrijving": "Lorem ipsum dolor sit amet, "
                "consectetur adipiscing elit.",
                "opsteller": organisation.pk,
                "publicatiestatus": PublicationStatusOptions.published,
                "publisher": organisation.pk,
                "registratiedatum": "2024-09-24T12:00:00Z",
                "uuid": response.json()["uuid"],
                "verantwoordelijke": organisation.pk,
                "verkorte_titel": "one",
                "bron_bewaartermijn": "Selectielijst gemeenten 2020",
                "selectiecategorie": "22.1.1",
                "archiefnominatie": ArchiveNominationChoices.retain,
                "archiefactiedatum": "2034-09-24",
                "toelichting_bewaartermijn": "extra data",
                "datum_begin_geldigheid": None,
                "datum_einde_geldigheid": None,
                "gepubliceerd_op": "2024-09-24T12:00:00Z",
                "ingetrokken_op": None,
            },
            "_cached_object_repr": "title one",
        }
        self.assertEqual(log.extra_data, expected_data)

    def test_update_publication(self):
        assert not TimelineLogProxy.objects.exists()
        organisation = OrganisationFactory.create(is_actief=True)
        ic, ic2 = InformationCategoryFactory.create_batch(
            2,
            bron_bewaartermijn="changed",
            selectiecategorie="changed",
            archiefnominatie=ArchiveNominationChoices.destroy,
            bewaartermijn=10,
            toelichting_bewaartermijn="changed",
        )
        topic = TopicFactory.create()
        with freeze_time("2024-09-24T12:00:00-00:00"):
            publication = PublicationFactory.create(
                informatie_categorieen=[ic2],
                eigenaar=self.organisation_member,
                publicatiestatus=PublicationStatusOptions.concept,
                publisher=organisation,
                verantwoordelijke=organisation,
                opsteller=organisation,
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
            )
        detail_url = api_reverse(
            "application:publication-detail",
            kwargs={"uuid": str(publication.uuid)},
        )
        data = {
            "informatieCategorieen": [str(ic.uuid)],
            "onderwerpen": [str(topic.uuid)],
            "publicatiestatus": PublicationStatusOptions.published,
            "publisher": str(organisation.uuid),
            "verantwoordelijke": str(organisation.uuid),
            "opsteller": str(organisation.uuid),
            "officieleTitel": "changed offical title",
            "verkorteTitel": "changed short title",
            "omschrijving": "changed description",
        }

        with freeze_time("2024-09-27T12:00:00-00:00"):
            response = self.client.put(detail_url, data, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.update,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": publication.pk,
                "informatie_categorieen": [ic.pk],
                "onderwerpen": [topic.pk],
                "eigenaar": self.organisation_member.pk,
                "eigenaar_groep": None,
                "laatst_gewijzigd_datum": "2024-09-27T12:00:00Z",
                "officiele_titel": "changed offical title",
                "omschrijving": "changed description",
                "opsteller": organisation.pk,
                "publicatiestatus": PublicationStatusOptions.published,
                "publisher": organisation.pk,
                "registratiedatum": "2024-09-24T12:00:00Z",
                "datum_begin_geldigheid": None,
                "datum_einde_geldigheid": None,
                "gepubliceerd_op": "2024-09-27T12:00:00Z",
                "ingetrokken_op": None,
                "uuid": response.json()["uuid"],
                "verantwoordelijke": organisation.pk,
                "verkorte_titel": "changed short title",
                "bron_bewaartermijn": "changed",
                "selectiecategorie": "changed",
                "archiefnominatie": ArchiveNominationChoices.destroy,
                "archiefactiedatum": "2034-09-27",
                "toelichting_bewaartermijn": "changed",
            },
            "_cached_object_repr": "changed offical title",
        }
        self.assertEqual(log.extra_data, expected_data)

    def test_partial_update_publication_status_to_also_revoked_documents(  # noqa: E501
        self,
    ):
        assert not TimelineLogProxy.objects.exists()
        topic, topic2 = TopicFactory.create_batch(2)
        ic, ic2 = InformationCategoryFactory.create_batch(2)
        organisation = OrganisationFactory.create(is_actief=True)
        with freeze_time("2024-09-27T00:14:00-00:00"):
            publication = PublicationFactory.create(
                publisher=organisation,
                verantwoordelijke=organisation,
                opsteller=organisation,
                informatie_categorieen=[ic, ic2],
                onderwerpen=[topic, topic2],
                eigenaar=self.organisation_member,
                publicatiestatus=PublicationStatusOptions.published,
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
                bron_bewaartermijn="Selectielijst gemeenten 2020",
                selectiecategorie="22.1.1",
                archiefnominatie=ArchiveNominationChoices.retain,
                archiefactiedatum=date(2025, 1, 1),
                toelichting_bewaartermijn="extra data",
            )
            published_document = DocumentFactory.create(
                publicatie=publication,
                publicatiestatus=PublicationStatusOptions.published,
                identifier="http://example.com/1",
                officiele_titel="title",
                creatiedatum="2024-10-17",
            )
            revoked_document = DocumentFactory.create(
                publicatie=publication,
                publicatiestatus=PublicationStatusOptions.revoked,
            )

        detail_url = api_reverse(
            "application:publication-detail",
            kwargs={"uuid": str(publication.uuid)},
        )
        data = {
            "publicatiestatus": PublicationStatusOptions.revoked,
        }

        with freeze_time("2024-09-28T00:14:00-00:00"):
            response = self.client.patch(detail_url, data, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        publication.refresh_from_db()
        published_document.refresh_from_db()
        revoked_document.refresh_from_db()

        self.assertEqual(TimelineLogProxy.objects.count(), 2)

        with self.subTest("update publication audit logging"):
            update_publication_log = TimelineLogProxy.objects.for_object(  # pyright: ignore[reportAttributeAccessIssue]
                publication
            ).get(extra_data__event=Events.update)

            expected_data = {
                "event": Events.update,
                "remarks": "remark",
                "acting_user": {"identifier": "id", "display_name": "username"},
                "object_data": {
                    "id": publication.pk,
                    "informatie_categorieen": [ic.pk, ic2.pk],
                    "onderwerpen": [topic.pk, topic2.pk],
                    "eigenaar": self.organisation_member.pk,
                    "eigenaar_groep": None,
                    "laatst_gewijzigd_datum": "2024-09-28T00:14:00Z",
                    "officiele_titel": "title one",
                    "omschrijving": "Lorem ipsum dolor sit amet, "
                    "consectetur adipiscing elit.",
                    "opsteller": organisation.pk,
                    "publicatiestatus": PublicationStatusOptions.revoked,
                    "publisher": organisation.pk,
                    "registratiedatum": "2024-09-27T00:14:00Z",
                    "datum_begin_geldigheid": None,
                    "datum_einde_geldigheid": None,
                    "gepubliceerd_op": "2024-09-27T00:14:00Z",
                    "ingetrokken_op": "2024-09-28T00:14:00Z",
                    "uuid": str(publication.uuid),
                    "verantwoordelijke": organisation.pk,
                    "verkorte_titel": "one",
                    "bron_bewaartermijn": "Selectielijst gemeenten 2020",
                    "selectiecategorie": "22.1.1",
                    "archiefnominatie": ArchiveNominationChoices.retain,
                    "archiefactiedatum": "2025-01-01",
                    "toelichting_bewaartermijn": "extra data",
                },
                "_cached_object_repr": "title one",
            }

            self.assertEqual(update_publication_log.extra_data, expected_data)

        with self.subTest("update published document audit logging"):
            update_publication_log = TimelineLogProxy.objects.for_object(  # pyright: ignore[reportAttributeAccessIssue]
                published_document
            ).get()

            expected_data = {
                "event": Events.update,
                "remarks": "remark",
                "acting_user": {"identifier": "id", "display_name": "username"},
                "object_data": {
                    "id": published_document.pk,
                    "lock": "",
                    "upload_complete": False,
                    "uuid": str(published_document.uuid),
                    "identifier": "http://example.com/1",
                    "publicatie": publication.id,
                    "publicatiestatus": PublicationStatusOptions.revoked,
                    "bestandsnaam": "unknown.bin",
                    "creatiedatum": "2024-10-17",
                    "omschrijving": "",
                    "document_uuid": None,
                    "bestandsomvang": 0,
                    "source_url": "",
                    "verkorte_titel": "",
                    "bestandsformaat": "unknown",
                    "officiele_titel": "title",
                    "document_service": None,
                    "registratiedatum": "2024-09-27T00:14:00Z",
                    "laatst_gewijzigd_datum": "2024-09-28T00:14:00Z",
                    "metadata_gestript_op": None,
                    "ontvangstdatum": None,
                    "datum_ondertekend": None,
                    "gepubliceerd_op": "2024-09-27T00:14:00Z",
                    "ingetrokken_op": "2024-09-28T00:14:00Z",
                },
                "_cached_object_repr": "title",
            }
            self.assertEqual(update_publication_log.extra_data, expected_data)

    def test_partial_update_publication_status_to_also_publish_documents(  # noqa: E501
        self,
    ):
        assert not TimelineLogProxy.objects.exists()
        topic, topic2 = TopicFactory.create_batch(2)
        ic, ic2 = InformationCategoryFactory.create_batch(
            2,
            bron_bewaartermijn="Selectielijst gemeenten 2020",
            selectiecategorie="22.1.1",
            archiefnominatie=ArchiveNominationChoices.retain,
            bewaartermijn=10,
            toelichting_bewaartermijn="extra data",
        )
        organisation = OrganisationFactory.create(is_actief=True)
        with freeze_time("2024-09-27T00:14:00-00:00"):
            publication = PublicationFactory.create(
                publisher=organisation,
                verantwoordelijke=organisation,
                opsteller=organisation,
                informatie_categorieen=[ic, ic2],
                onderwerpen=[topic, topic2],
                eigenaar=self.organisation_member,
                publicatiestatus=PublicationStatusOptions.concept,
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
                bron_bewaartermijn="will change",
                selectiecategorie="will change",
                archiefnominatie=ArchiveNominationChoices.retain,
                archiefactiedatum=date(2025, 1, 1),
                toelichting_bewaartermijn="will change",
            )
            concept_document = DocumentFactory.create(
                publicatie=publication,
                publicatiestatus=PublicationStatusOptions.concept,
                identifier="http://example.com/2",
                officiele_titel="title two",
                creatiedatum="2024-10-17",
            )

        detail_url = api_reverse(
            "application:publication-detail",
            kwargs={"uuid": str(publication.uuid)},
        )
        data = {
            "publicatiestatus": PublicationStatusOptions.published,
        }

        with freeze_time("2024-09-28T00:14:00-00:00"):
            response = self.client.patch(detail_url, data, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        publication.refresh_from_db()
        concept_document.refresh_from_db()

        self.assertEqual(TimelineLogProxy.objects.count(), 2)

        with self.subTest("update publication audit logging"):
            update_publication_log = TimelineLogProxy.objects.for_object(  # pyright: ignore[reportAttributeAccessIssue]
                publication
            ).get(extra_data__event=Events.update)

            expected_data = {
                "event": Events.update,
                "remarks": "remark",
                "acting_user": {"identifier": "id", "display_name": "username"},
                "object_data": {
                    "id": publication.pk,
                    "informatie_categorieen": [ic.pk, ic2.pk],
                    "onderwerpen": [topic.pk, topic2.pk],
                    "eigenaar": self.organisation_member.pk,
                    "eigenaar_groep": None,
                    "laatst_gewijzigd_datum": "2024-09-28T00:14:00Z",
                    "officiele_titel": "title one",
                    "omschrijving": "Lorem ipsum dolor sit amet, "
                    "consectetur adipiscing elit.",
                    "opsteller": organisation.pk,
                    "publicatiestatus": PublicationStatusOptions.published,
                    "publisher": organisation.pk,
                    "registratiedatum": "2024-09-27T00:14:00Z",
                    "datum_begin_geldigheid": None,
                    "datum_einde_geldigheid": None,
                    "gepubliceerd_op": "2024-09-28T00:14:00Z",
                    "ingetrokken_op": None,
                    "uuid": str(publication.uuid),
                    "verantwoordelijke": organisation.pk,
                    "verkorte_titel": "one",
                    "bron_bewaartermijn": "Selectielijst gemeenten 2020",
                    "selectiecategorie": "22.1.1",
                    "archiefnominatie": ArchiveNominationChoices.retain,
                    "archiefactiedatum": "2034-09-28",
                    "toelichting_bewaartermijn": "extra data",
                },
                "_cached_object_repr": "title one",
            }

            self.assertEqual(update_publication_log.extra_data, expected_data)

        with self.subTest("update concept document audit logging"):
            update_publication_log = TimelineLogProxy.objects.for_object(  # pyright: ignore[reportAttributeAccessIssue]
                concept_document
            ).get()

            expected_data = {
                "event": Events.update,
                "remarks": "remark",
                "acting_user": {"identifier": "id", "display_name": "username"},
                "object_data": {
                    "id": concept_document.pk,
                    "lock": "",
                    "upload_complete": False,
                    "uuid": str(concept_document.uuid),
                    "identifier": "http://example.com/2",
                    "publicatie": publication.id,
                    "publicatiestatus": PublicationStatusOptions.published,
                    "bestandsnaam": "unknown.bin",
                    "creatiedatum": "2024-10-17",
                    "omschrijving": "",
                    "document_uuid": None,
                    "bestandsomvang": 0,
                    "source_url": "",
                    "verkorte_titel": "",
                    "bestandsformaat": "unknown",
                    "officiele_titel": "title two",
                    "document_service": None,
                    "registratiedatum": "2024-09-27T00:14:00Z",
                    "laatst_gewijzigd_datum": "2024-09-28T00:14:00Z",
                    "metadata_gestript_op": None,
                    "ontvangstdatum": None,
                    "datum_ondertekend": None,
                    "gepubliceerd_op": "2024-09-28T00:14:00Z",
                    "ingetrokken_op": None,
                },
                "_cached_object_repr": "title two",
            }
            self.assertEqual(update_publication_log.extra_data, expected_data)

    def test_destroy_publication(self):
        assert not TimelineLogProxy.objects.exists()
        ic = InformationCategoryFactory.create()
        organisation = OrganisationFactory.create(is_actief=True)
        with freeze_time("2024-09-24T12:00:00-00:00"):
            publication = PublicationFactory.create(
                informatie_categorieen=[ic],
                publicatiestatus=PublicationStatusOptions.concept,
                publisher=organisation,
                verantwoordelijke=organisation,
                opsteller=organisation,
                eigenaar=self.organisation_member,
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
                bron_bewaartermijn="Selectielijst gemeenten 2020",
                selectiecategorie="22.1.1",
                archiefnominatie=ArchiveNominationChoices.retain,
                archiefactiedatum=date(2025, 1, 1),
                toelichting_bewaartermijn="extra data",
            )
        detail_url = api_reverse(
            "application:publication-detail",
            kwargs={"uuid": str(publication.uuid)},
        )

        with freeze_time("2024-09-27T12:00:00-00:00"):
            response = self.client.delete(detail_url, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.delete,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": publication.id,
                "informatie_categorieen": [ic.id],
                "onderwerpen": [],
                "eigenaar": self.organisation_member.pk,
                "eigenaar_groep": None,
                "laatst_gewijzigd_datum": "2024-09-24T12:00:00Z",
                "officiele_titel": "title one",
                "omschrijving": (
                    "Lorem ipsum dolor sit amet, consectetur adipiscing elit."
                ),
                "opsteller": organisation.pk,
                "publicatiestatus": PublicationStatusOptions.concept,
                "publisher": organisation.pk,
                "registratiedatum": "2024-09-24T12:00:00Z",
                "uuid": str(publication.uuid),
                "verantwoordelijke": organisation.pk,
                "verkorte_titel": "one",
                "bron_bewaartermijn": "Selectielijst gemeenten 2020",
                "selectiecategorie": "22.1.1",
                "archiefnominatie": ArchiveNominationChoices.retain,
                "archiefactiedatum": "2025-01-01",
                "toelichting_bewaartermijn": "extra data",
                "datum_begin_geldigheid": None,
                "datum_einde_geldigheid": None,
                "gepubliceerd_op": None,
                "ingetrokken_op": None,
            },
            "_cached_object_repr": "title one",
        }

        self.assertEqual(log.extra_data, expected_data)


class DocumentLoggingTests(TokenAuthMixin, APITestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.organisation_member = OrganisationMemberFactory.create(
            identifier=AUDIT_HEADERS["AUDIT_USER_ID"],
            naam=AUDIT_HEADERS["AUDIT_USER_REPRESENTATION"],
        )

    def test_detail_logging(self):
        assert not TimelineLogProxy.objects.exists()
        document = DocumentFactory.create(officiele_titel="title one")
        detail_url = api_reverse(
            "application:document-detail",
            kwargs={"uuid": str(document.uuid)},
        )

        response = self.client.get(detail_url, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.read,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "_cached_object_repr": "title one",
        }
        self.assertEqual(log.extra_data, expected_data)

    def test_update_document(self):
        assert not TimelineLogProxy.objects.exists()
        publication = PublicationFactory.create(
            publicatiestatus=PublicationStatusOptions.published
        )
        with freeze_time("2024-09-27T12:00:00-00:00"):
            document = DocumentFactory.create(
                publicatie=publication,
                publicatiestatus=PublicationStatusOptions.published,
                identifier="document-1",
                officiele_titel="title one",
                verkorte_titel="one",
                omschrijving="Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
                creatiedatum="2024-01-01",
            )

        detail_url = api_reverse(
            "application:document-detail",
            kwargs={"uuid": str(document.uuid)},
        )

        data = {
            "officieleTitel": "changed officiele_title",
            "verkorteTitel": "changed verkorte_title",
            "omschrijving": "changed omschrijving",
            "publicatiestatus": PublicationStatusOptions.published,
        }

        with freeze_time("2024-09-27T12:00:00-00:00"):
            response = self.client.put(detail_url, data, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.update,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "bestandsformaat": "unknown",
                "bestandsnaam": "unknown.bin",
                "bestandsomvang": 0,
                "source_url": "",
                "creatiedatum": "2024-01-01",
                "document_service": None,
                "document_uuid": None,
                "id": document.pk,
                "identifier": "document-1",
                "laatst_gewijzigd_datum": "2024-09-27T12:00:00Z",
                "lock": "",
                "upload_complete": False,
                "officiele_titel": "changed officiele_title",
                "omschrijving": "changed omschrijving",
                "publicatie": publication.pk,
                "publicatiestatus": PublicationStatusOptions.published,
                "registratiedatum": "2024-09-27T12:00:00Z",
                "uuid": str(document.uuid),
                "verkorte_titel": "changed verkorte_title",
                "ontvangstdatum": None,
                "datum_ondertekend": None,
                "gepubliceerd_op": "2024-09-27T12:00:00Z",
                "ingetrokken_op": None,
                "metadata_gestript_op": None,
            },
            "_cached_object_repr": "changed officiele_title",
        }

        self.assertEqual(log.extra_data, expected_data)

    @patch("woo_publications.publications.api.mixins.get_client")
    def test_download_logging(self, mock_get_client):
        class MockResponse:
            headers = {"Content-Length": 0}
            status_code = 200

        # mock out the actual download, we don't care about the main result, only about
        # the audit logs
        mock_download = (
            mock_get_client.return_value.__enter__.return_value.download_document
        )
        mock_download.return_value = (MockResponse(), (b"",))
        information_category = InformationCategoryFactory.create()
        document = DocumentFactory.create(
            publicatie__informatie_categorieen=[information_category],
            bestandsomvang=5,
            with_registered_document=True,
            upload_complete=True,
        )
        endpoint = api_reverse(
            "application:document-download", kwargs={"uuid": document.uuid}
        )

        response = self.client.get(endpoint, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        log = TimelineLogProxy.objects.get()
        self.assertEqual(log.content_object, document)
        expected_data = {
            "event": Events.download,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "_cached_object_repr": document.officiele_titel,
        }
        self.assertEqual(log.extra_data, expected_data)


class InzageProcedureApiLoggingTests(TokenAuthMixin, APITestCase):
    maxDiff = None

    def test_detail_inzage_procedure_logging(self):
        publication = PublicationFactory.create(officiele_titel="Lorem Ipsum")
        inzage_procedure = InzageProcedureFactory.create(
            publicatie=publication,
            url_bekendmaking="https://www.example.com/bekendmaking/one",
            toelichting="Some information about the first inzage procedure",
            beschikbaar_rechtsmiddel=LegalProcedureOptions.objection,
            url_reactieformulier="https://www.example.com/reactieformulier/one",
            datum_begin_inzagetermijn=datetime.date(2020, 1, 1),
            datum_einde_inzagetermijn=datetime.date(2025, 1, 1),
        )
        detail_url = api_reverse(
            "application:inzageprocedure-detail",
            kwargs={"uuid": str(inzage_procedure.uuid)},
        )

        response = self.client.get(detail_url, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        log = TimelineLogProxy.objects.get()
        expected_data = {
            "event": Events.read,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "_cached_object_repr": "Lorem Ipsum",
        }
        self.assertEqual(log.extra_data, expected_data)

    def test_create_inzage_procedure_logging(self):
        assert InzageProcedure.objects.count() == 0

        publication = PublicationFactory.create(officiele_titel="Lorem Ipsum")
        url = api_reverse("application:inzageprocedure-list")
        body = {
            "publicatie": str(publication.uuid),
            "urlBekendmaking": "https://www.example.com/bekendmaking",
            "toelichting": "toelichting",
            "beschikbaarRechtsmiddel": LegalProcedureOptions.objection,
            "urlReactieformulier": "https://www.example.com/reactieformulier",
            "datumBeginInzagetermijn": "2020-01-01",
            "datumEindeInzagetermijn": "2025-01-02",
            "automatischIntrekken": True,
        }

        response = self.client.post(url, data=body, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        added_item = InzageProcedure.objects.get()
        log = TimelineLogProxy.objects.get()

        expected_data = {
            "event": Events.create,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": added_item.pk,
                "uuid": str(added_item.uuid),
                "publicatie": publication.pk,
                "url_bekendmaking": "https://www.example.com/bekendmaking",
                "toelichting": "toelichting",
                "beschikbaar_rechtsmiddel": LegalProcedureOptions.objection,
                "url_reactieformulier": "https://www.example.com/reactieformulier",
                "datum_begin_inzagetermijn": "2020-01-01",
                "datum_einde_inzagetermijn": "2025-01-02",
                "automatisch_intrekken": True,
            },
            "_cached_object_repr": "Lorem Ipsum",
        }

        self.assertEqual(log.extra_data, expected_data)

    def test_update_inzage_procedure_logging(self):
        assert InzageProcedure.objects.count() == 0

        publication = PublicationFactory.create(officiele_titel="Lorem Ipsum")
        inzage_procedure = InzageProcedureFactory.create(
            publicatie=publication,
            url_bekendmaking="https://www.example.com/bekendmaking/one",
            toelichting="Some information about the first inzage procedure",
            beschikbaar_rechtsmiddel=LegalProcedureOptions.objection,
            url_reactieformulier="https://www.example.com/reactieformulier/one",
            datum_begin_inzagetermijn=datetime.date(2020, 1, 1),
            datum_einde_inzagetermijn=datetime.date(2025, 1, 1),
            automatisch_intrekken=False,
        )
        detail_url = api_reverse(
            "application:inzageprocedure-detail",
            kwargs={"uuid": str(inzage_procedure.uuid)},
        )
        body = {
            "publicatie": str(publication.uuid),
            "urlBekendmaking": "https://www.example.com/bekendmaking/changed",
            "toelichting": "changed",
            "beschikbaarRechtsmiddel": LegalProcedureOptions.perspective,
            "urlReactieformulier": "https://www.example.com/reactieformulier/changed",
            "datumBeginInzagetermijn": "2000-01-01",
            "datumEindeInzagetermijn": "2015-01-02",
            "automatischIntrekken": True,
        }

        response = self.client.put(detail_url, data=body, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        inzage_procedure.refresh_from_db()

        log = TimelineLogProxy.objects.get()

        expected_data = {
            "event": Events.update,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": inzage_procedure.pk,
                "uuid": str(inzage_procedure.uuid),
                "publicatie": publication.pk,
                "url_bekendmaking": "https://www.example.com/bekendmaking/changed",
                "toelichting": "changed",
                "beschikbaar_rechtsmiddel": LegalProcedureOptions.perspective,
                "url_reactieformulier": "https://www.example.com/reactieformulier/changed",
                "datum_begin_inzagetermijn": "2000-01-01",
                "datum_einde_inzagetermijn": "2015-01-02",
                "automatisch_intrekken": True,
            },
            "_cached_object_repr": "Lorem Ipsum",
        }

        self.assertEqual(log.extra_data, expected_data)

    def test_destroy_inzage_procedure_logging(self):
        publication = PublicationFactory.create(officiele_titel="Lorem Ipsum")
        inzage_procedure = InzageProcedureFactory.create(
            publicatie=publication,
            url_bekendmaking="https://example.com/bekendmaking",
            toelichting="bla",
            beschikbaar_rechtsmiddel=LegalProcedureOptions.objection,
            url_reactieformulier="https://example.com/reactieformulier",
            datum_begin_inzagetermijn=datetime.date(2008, 9, 10),
            datum_einde_inzagetermijn=datetime.date(2010, 9, 8),
            automatisch_intrekken=True,
        )

        detail_url = api_reverse(
            "application:inzageprocedure-detail",
            kwargs={"uuid": str(inzage_procedure.uuid)},
        )

        response = self.client.delete(detail_url, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        log = TimelineLogProxy.objects.get()

        expected_data = {
            "event": Events.delete,
            "remarks": "remark",
            "acting_user": {"identifier": "id", "display_name": "username"},
            "object_data": {
                "id": inzage_procedure.pk,
                "uuid": str(inzage_procedure.uuid),
                "publicatie": publication.pk,
                "url_bekendmaking": "https://example.com/bekendmaking",
                "toelichting": "bla",
                "beschikbaar_rechtsmiddel": LegalProcedureOptions.objection,
                "url_reactieformulier": "https://example.com/reactieformulier",
                "datum_begin_inzagetermijn": "2008-09-10",
                "datum_einde_inzagetermijn": "2010-09-08",
                "automatisch_intrekken": True,
            },
            "_cached_object_repr": "Lorem Ipsum",
        }
        self.assertEqual(log.extra_data, expected_data)


class ReuseApiLoggingTests(TokenAuthMixin, APITestCase):
    @patch("woo_publications.publications.api.mixins.audit_api_download")
    @patch("woo_publications.publications.api.mixins.get_client")
    def test_audit_api_download_not_triggered(
        self, mock_get_client, mock_audit_api_download
    ):
        class MockResponse:
            headers = {"Content-Length": 0}
            status_code = 200

        # mock out the actual download, we don't care about the main result, only about
        # the audit logs
        mock_download = (
            mock_get_client.return_value.__enter__.return_value.download_document
        )
        mock_download.return_value = (MockResponse(), (b"",))
        information_category = InformationCategoryFactory.create()
        document = DocumentFactory.create(
            publicatie__informatie_categorieen=[information_category],
            bestandsomvang=5,
            with_registered_document=True,
            upload_complete=True,
        )
        endpoint = api_reverse(
            "reuse:document-download", kwargs={"uuid": document.uuid}
        )

        response = self.client.get(endpoint, headers=AUDIT_HEADERS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_audit_api_download.assert_not_called()
