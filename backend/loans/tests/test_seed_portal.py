"""The demo data: old numbers stay, the new rows are added after them."""
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TransactionTestCase

from loans import services, trust
from loans.models import Client, Installment, Loan, LoanBalance, LoanProduct, Payment

from .test_seed_password import reload_seed


class SeedPortalTests(TransactionTestCase):
    """The command runs TRUNCATE, so this is not a normal TestCase."""

    def tearDown(self):
        reload_seed()

    def seed(self, *args):
        out = StringIO()
        call_command("seed_demo", *args, stdout=out)
        return out.getvalue()

    def test_old_numbers_do_not_change(self):
        self.seed("--reset")
        self.assertEqual(sorted(Loan.objects.values_list("pk", flat=True)), [101, 102, 103, 104, 105, 106, 107, 108])
        self.assertEqual(services.portfolio_summary()["par30_percent"], Decimal("64.2"))
        self.assertEqual(LoanBalance.objects.get(loan_id=102).balance, Decimal("1111614.05"))
        self.assertEqual(LoanBalance.objects.get(loan_id=102).days_past_due, 80)
        self.assertEqual(Loan.objects.filter(status="disbursed").count(), 3)  # the new loans are closed

    def test_new_rows_come_after_the_old_ones(self):
        self.seed("--reset")
        madina = Client.objects.get(full_name="Madina Tokova")
        self.assertGreaterEqual(madina.pk, 5)
        self.assertEqual(sorted(madina.loans.values_list("pk", flat=True)), [107, 108])
        self.assertEqual(madina.user.username, "client2")
        # the next loan gets number 109
        self.assertEqual(Loan.objects.order_by("-pk").first().pk, 108)
        next_id = Loan.objects.create(
            client=madina, officer=Loan.objects.get(pk=101).officer, product=LoanProduct.objects.first(),
            amount_kzt=1000, term_months=1, rate_percent=1).pk
        self.assertEqual(next_id, 109)

    def test_madina_is_level_2_and_the_old_clients_are_not(self):
        self.seed("--reset")
        s = trust.trust_summary(Client.objects.get(full_name="Madina Tokova"))
        self.assertEqual((s["level"], s["clean_loans"], s["paused"]), (2, 2, False))
        for name in ("Aigerim Bekova", "Marat Seitkali", "Dana Omarova", "Nurlan Akhmetov"):
            self.assertEqual(trust.trust_summary(Client.objects.get(full_name=name))["level"], 0, name)

    def test_was_late_follows_the_story(self):
        self.seed("--reset")
        late = {pk: Installment.objects.filter(loan_id=pk, was_late=True).count() for pk in (101, 102, 103, 107, 108)}
        self.assertEqual(late, {101: 0, 102: 3, 103: 1, 107: 0, 108: 0})  # not marked by the seed order

    def test_payment_lists_stay_the_same_on_page_one(self):
        self.seed("--reset")
        newest = list(Payment.objects.order_by("-paid_at", "-payment_id")[:8].values_list("loan_id", flat=True))
        self.assertTrue(set(newest) <= {101, 102, 103})  # Madina's payments are the oldest ones

    def test_second_run_and_reset(self):
        self.seed("--reset")
        self.assertIn("already exists", self.seed("--if-empty"))
        self.seed("--reset")
        self.assertEqual(Loan.objects.count(), 8)

    def test_a_weak_demo_password_only_gives_a_warning(self):
        reload_seed(DEMO_PASSWORD="weak")
        out = self.seed("--reset")
        self.assertIn("Warning", out)
        self.assertIn("password policy", out)
        self.assertNotIn("weak\n", out)  # the value is not printed
        reload_seed()
        self.assertNotIn("Warning", self.seed("--reset"))
