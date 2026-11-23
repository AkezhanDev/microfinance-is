"""The new table and column: constraints, protection, and a migration that is safe on a database with data."""
from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.test import TransactionTestCase

from loans.models import AiReconcileRun, UnmatchedPayment

from .reconcile_base import ReconcileBase, make_row

RUN = dict(language="en", input_hash="h", mode="stub", rule_action="needs_human", rule_confidence="low", action="needs_human", confidence="low")


class RunTableTests(ReconcileBase):
    def test_mode_must_be_stub_or_live(self):
        row = make_row()
        with self.assertRaises(IntegrityError), transaction.atomic():
            AiReconcileRun.objects.create(unmatched=row, **{**RUN, "mode": "oops"})

    def test_numbers_cannot_be_negative(self):
        row = make_row()
        for field in ("prompt_tokens", "completion_tokens", "latency_ms"):
            with self.assertRaises(IntegrityError), transaction.atomic():
                AiReconcileRun.objects.create(unmatched=row, **RUN, **{field: -1})

    def test_a_row_with_runs_cannot_be_deleted(self):
        row = make_row()
        AiReconcileRun.objects.create(unmatched=row, **RUN)
        with self.assertRaises(ProtectedError):
            row.delete()

    def test_deleting_the_user_keeps_the_run(self):
        row = make_row()
        run = AiReconcileRun.objects.create(unmatched=row, created_by=self.collector, **RUN)
        self.collector.delete()
        run.refresh_from_db()
        self.assertIsNone(run.created_by_id)

    def test_the_loan_number_is_a_plain_number_without_a_link(self):
        row = make_row()
        run = AiReconcileRun.objects.create(unmatched=row, loan_id=987654, **RUN)  # no such loan: allowed on purpose
        self.assertEqual(AiReconcileRun.objects.get(pk=run.pk).loan_id, 987654)

    def test_a_new_row_has_an_empty_description(self):
        self.assertEqual(UnmatchedPayment.objects.create(bank_ref="D-1", reason="x").description, "")

    def test_there_are_no_model_changes_without_a_migration(self):
        call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())  # exits with an error when something is missing


class MigrationTests(TransactionTestCase):
    """Goes back to 0006, adds a row the old way, goes forward again. The migration only adds a column and a table."""

    def test_0007_applies_on_a_database_with_data_and_can_go_back(self):
        executor = MigrationExecutor(connection)
        executor.migrate([("loans", "0006_payment_intents")])
        old = executor.loader.project_state([("loans", "0006_payment_intents")]).apps
        old.get_model("loans", "UnmatchedPayment").objects.create(bank_ref="OLD-1", reason="Loan not found")
        with connection.cursor() as cur:
            cur.execute("SELECT to_regclass('ai_reconcile_runs')")
            self.assertIsNone(cur.fetchone()[0])
        try:
            executor = MigrationExecutor(connection)
            executor.migrate([("loans", "0007_ai_reconcile")])
            self.assertEqual(UnmatchedPayment.objects.get(bank_ref="OLD-1").description, "")
            with connection.cursor() as cur:
                cur.execute("SELECT to_regclass('ai_reconcile_runs')")
                self.assertIsNotNone(cur.fetchone()[0])
        finally:
            MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())  # leave the database up to date


class OldCodeSafetyTests(TransactionTestCase):
    """During a deploy, and after a rollback, the old code runs on the new database. It does not know the new column."""

    def test_a_row_can_be_inserted_without_the_description_column(self):
        with connection.cursor() as cur:
            cur.execute("INSERT INTO unmatched_payments (bank_ref, raw_loan_ref, raw_amount, raw_date, reason, status, note, created_at) "
                        "VALUES ('OLD-CODE-1', '', '', '', 'Loan not found', 'open', '', now())")
            cur.execute("SELECT description FROM unmatched_payments WHERE bank_ref = 'OLD-CODE-1'")
            self.assertEqual(cur.fetchone()[0], "")
