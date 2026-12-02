from django_test_migrations.contrib.unittest_case import MigratorTestCase

from ..constants import PermissionOptions
from ..models import generate_token, hash_token


class HashTokenMigrationTest(MigratorTestCase):
    migrate_from = ("api", "0005_application_viewed_token_at")
    migrate_to = ("api", "0006_alter_application_token")

    def prepare(self):
        Application = self.old_state.apps.get_model("api", "application")

        for _ in range(3):
            Application.objects.create(
                permissions=[PermissionOptions.read, PermissionOptions.write]
            )

        tokens = []

        for application in Application.objects.all():
            application.token = generate_token()
            tokens.append(application.token)
            application.save()

        self.tokens = tokens

    def test_0005_alter_application_token(self):
        Application = self.new_state.apps.get_model("api", "application")

        # ``TokenAuthentication`` queries the current model, whose columns this state
        # may lack, so check what it relies on: the stored token is ``hash_token(key)``
        self.assertEqual(
            set(Application.objects.values_list("token", flat=True)),
            {hash_token(token) for token in self.tokens},
        )
