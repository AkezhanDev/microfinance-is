"""The backup and restore commands (server side). Not an API test: it uses TRUNCATE."""
from django.test import TransactionTestCase

from loans import services
from loans.models import Loan

from .helpers import ago, make_active_loan, make_client, make_product, make_staff


class BackupCommandTests(TransactionTestCase):
    """TRUNCATE inside restore needs a real transaction, so this is not a normal TestCase."""

    def test_backup_and_restore_commands(self):
        import tempfile
        from pathlib import Path
        from django.core.management import call_command

        staff = make_staff()
        client = make_client(income=5_000_000)
        loan = make_active_loan(staff, client, make_product(), 300_000, 6, disbursed=ago(40))
        services.post_payment(loan.pk, 5000, ago(1), "BK-1")
        with tempfile.TemporaryDirectory() as folder:
            call_command("backup", dir=folder, verbosity=0)
            file = next(Path(folder).glob("*.json"))
            # Break the data, then restore it.
            from django.db import connection
            with connection.cursor() as cur:
                cur.execute("TRUNCATE payments, installments, loan_decisions, loans CASCADE")
            self.assertEqual(Loan.objects.count(), 0)
            call_command("restore", str(file), yes=True, verbosity=0)
            restored = Loan.objects.get(pk=loan.pk)
            self.assertEqual(restored.installments.count(), 6)
            self.assertEqual(restored.payments.get().bank_ref, "BK-1")
            self.assertEqual(restored.decisions.count(), 1)

    def test_restore_works_when_the_users_have_other_ids(self):
        """After seed_demo --reset the users are new rows with new ids: the restore must still bring the old data back."""
        import tempfile
        from pathlib import Path
        from django.contrib.auth import get_user_model
        from django.core.management import call_command

        staff = make_staff()
        loan = make_active_loan(staff, make_client(income=5_000_000), make_product(), 300_000, 6, disbursed=ago(40))
        old_officer_id = staff["officer1"].user_id
        with tempfile.TemporaryDirectory() as folder:
            call_command("backup", dir=folder, verbosity=0)
            file = next(Path(folder).glob("*.json"))
            call_command("seed_demo", reset=True, verbosity=0)  # new users with the same names and new ids
            self.assertNotEqual(get_user_model().objects.get(username="officer1").pk, old_officer_id)
            call_command("restore", str(file), yes=True, verbosity=0)
        self.assertEqual(get_user_model().objects.get(username="officer1").pk, old_officer_id)
        self.assertEqual(Loan.objects.get(pk=loan.pk).installments.count(), 6)

    def test_restore_refuses_a_file_that_is_not_json(self):
        import tempfile
        from pathlib import Path
        from django.core.management import CommandError, call_command

        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "bad.json"
            bad.write_text("not json", encoding="utf-8")
            staff = make_staff()
            loan = make_active_loan(staff, make_client(income=5_000_000), make_product(), 300_000, 6, disbursed=ago(40))
            with self.assertRaises(CommandError):
                call_command("restore", str(bad), yes=True, verbosity=0)
        self.assertEqual(Loan.objects.get(pk=loan.pk).installments.count(), 6)  # the wipe was rolled back: nothing changed
