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
