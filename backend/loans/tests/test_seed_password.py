"""seed_demo takes the demo password from DEMO_PASSWORD (default Demo12345!)."""
import importlib
import os
from unittest import mock

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TransactionTestCase

from loans.management.commands import seed_demo


def reload_seed(**env):
    """Import seed_demo again with another environment (the password is read at import)."""
    with mock.patch.dict(os.environ, env):
        os.environ.pop("DEMO_PASSWORD", None) if "DEMO_PASSWORD" not in env else None
        return importlib.reload(seed_demo)


class SeedPasswordTests(TransactionTestCase):
    """The full command runs TRUNCATE, so this is not a normal TestCase."""

    def tearDown(self):
        reload_seed()  # back to the real environment for the other tests

    def test_default_password(self):
        self.assertEqual(reload_seed().DEMO_PASSWORD, "Demo12345!")

    def test_the_default_password_is_still_printed_for_local_work(self):
        reload_seed()
        out = StringIO()
        call_command("seed_demo", "--reset", stdout=out)
        self.assertIn("Demo12345!", out.getvalue())

    def test_password_from_the_environment(self):
        self.assertEqual(reload_seed(DEMO_PASSWORD="Other-Pass-77").DEMO_PASSWORD, "Other-Pass-77")

    def test_an_empty_value_uses_the_default(self):
        self.assertEqual(reload_seed(DEMO_PASSWORD="").DEMO_PASSWORD, "Demo12345!")

    def test_the_demo_users_get_that_password(self):
        reload_seed(DEMO_PASSWORD="Other-Pass-77")
        # The command reads the module value, which was set when the environment had the new password.
        out = StringIO()
        call_command("seed_demo", "--reset", stdout=out)
        self.assertNotIn("Other-Pass-77", out.getvalue())  # the log must not show a password the owner chose
        self.assertIn("DEMO_PASSWORD", out.getvalue())
        user = get_user_model().objects.get(username="officer1")
        self.assertTrue(user.check_password("Other-Pass-77"))
        self.assertFalse(user.check_password("Demo12345!"))
        self.assertTrue(get_user_model().objects.get(username="client1").check_password("Other-Pass-77"))
