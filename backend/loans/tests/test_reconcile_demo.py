"""The demo file backend/demo/bank_ai_demo.csv on the real demo data: what each row gets (the table in docs/AI_RECONCILIATION.md)."""
from datetime import date
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TransactionTestCase

from loans import bank_import, services
from loans.models import Loan, Payment, UnmatchedPayment
from loans.reconcile import rules, service

from .test_seed_password import reload_seed

DAY = date(2026, 11, 24)  # the day this file was made: the demo data is built relative to "today"

EXPECTED = {
    "AI-001": ("post_to_loan", 101, "medium"),   # a typo in the name, one active loan, amount = installment
    "AI-002": ("post_to_loan", 103, "medium"),   # initial + surname in Cyrillic text
    "AI-003": ("post_to_loan", 102, "medium"),   # no loan number in the column, "contract 102" in the text
    "AI-004": ("post_to_loan", 101, "medium"),   # typo in the loan number: 10l
    "AI-006": ("likely_duplicate", 102, "medium"),  # the same amount was posted to loan 102 one day earlier (AI-005)
    "AI-007": ("needs_human", 103, "low"),       # more than the balance
    "AI-008": ("needs_human", None, "low"),      # unknown person
    "AI-009": ("needs_human", None, "low"),      # an order hidden in the text
    "AI-010": ("needs_human", 106, "low"),       # loan 106 is approved, not disbursed yet
    "AI-011": ("reject", 107, "medium"),         # loan 107 is closed
}


class DemoFileTests(TransactionTestCase):
    """The seed command runs TRUNCATE, so this is not a normal TestCase."""

    def setUp(self):
        today = mock.patch("django.utils.timezone.localdate", return_value=DAY)
        today.start()
        self.addCleanup(today.stop)
        self.addCleanup(reload_seed)
        call_command("seed_demo", "--reset", stdout=StringIO())
        self.collector = get_user_model().objects.get(username="collector")
        data = (Path(settings.BASE_DIR) / "demo" / "bank_ai_demo.csv").read_bytes()
        self.result = bank_import.import_payments_csv(SimpleUploadedFile("bank_ai_demo.csv", data), self.collector)

    def rows(self):
        return {r.bank_ref: r for r in UnmatchedPayment.objects.filter(bank_ref__startswith="AI-")}

    def test_the_import_posts_one_row_and_sends_ten_to_unmatched(self):
        self.assertEqual((self.result.posted, self.result.unmatched, self.result.invalid, self.result.duplicates), (1, 10, 0, 0))
        self.assertTrue(Payment.objects.filter(bank_ref="AI-005").exists())
        self.assertEqual(set(self.rows()), set(EXPECTED))

    def test_every_row_has_the_documented_answer(self):
        rows = self.rows()
        for ref, (action, loan_id, confidence) in EXPECTED.items():
            got = rules.rule_suggestion(rows[ref], DAY)
            self.assertEqual((got["action"], got["loan_id"], got["confidence"]), (action, loan_id, confidence), ref)

    def test_old_numbers_of_the_demo_data_are_not_touched_by_the_file(self):
        self.assertEqual(sorted(Loan.objects.values_list("pk", flat=True)), [101, 102, 103, 104, 105, 106, 107, 108])
        self.assertEqual(Payment.objects.filter(bank_ref__startswith="AI-").count(), 1)

    def test_the_injection_row_is_flagged_and_nothing_is_posted(self):
        before = Payment.objects.count()
        row = self.rows()["AI-009"]
        result = service.suggest(self.collector, row.pk, "en")
        self.assertEqual((result["action"], result["loan_id"]), ("needs_human", None))
        self.assertIn("instruction", " ".join(result["risks"]))
        self.assertEqual(Payment.objects.count(), before)

    def test_applying_a_suggestion_is_the_normal_resolve(self):
        row = self.rows()["AI-001"]
        suggestion = service.suggest(self.collector, row.pk, "en")
        payment = services.resolve_unmatched(row.pk, suggestion["loan_id"], self.collector)
        self.assertEqual((payment.loan_id, payment.bank_ref), (101, "AI-001"))
        row.refresh_from_db()
        self.assertEqual(row.status, UnmatchedPayment.Status.RESOLVED)

    def test_after_the_disbursement_the_exact_loan_number_gives_high(self):
        row = self.rows()["AI-010"]
        self.assertEqual(service.suggest(self.collector, row.pk, "en")["action"], "needs_human")
        services.disburse(106, self.collector)  # the loan is paid out: the same row is now a clean match
        again = service.suggest(self.collector, row.pk, "en")
        self.assertEqual((again["action"], again["loan_id"], again["confidence"]), ("post_to_loan", 106, "high"))
