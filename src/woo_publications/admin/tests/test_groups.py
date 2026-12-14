from django.contrib.auth.models import Group
from django.test import TestCase


class DefaultGroupsAdminTests(TestCase):
    def test_functional_beheerder_is_subset_of_technical_beheerder(self):
        functional_beheerder = Group.objects.get(name="FunctioneelBeheer")
        technical_beheerder = Group.objects.get(name="TechnischBeheer")

        self.assertTrue(
            all(
                technical_beheerder.permissions.filter(pk=item.pk).exists()
                for item in functional_beheerder.permissions.all()
            )
        )
