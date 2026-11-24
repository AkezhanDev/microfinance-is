"""Rules inside the database (migration 0008): they hold even when the code of the services is skipped."""
from datetime import timedelta
from decimal import Decimal

from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from loans import services
from loans.models import Loan, LoanProduct, Payment

from .api_base import ApiBase


def refused(test, sql, params=(), text=""):
    """The statement must fail in the database (and the failure is rolled back)."""
    with test.assertRaises(DatabaseError) as caught, transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(sql, params)
    if text:
        test.assertIn(text, str(caught.exception))


class LoanRuleTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.big = services.create_loan(self.anna, self.s["officer1"], self.product, 1_500_000, 12)
        self.small = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)

    def test_a_loan_cannot_become_approved_without_approvals(self):
        refused(self, "UPDATE loans SET status = 'approved' WHERE loan_id = %s", [self.small.pk], "needs an approval")

    def test_a_big_loan_needs_two_approvals_one_from_the_risk_manager(self):
        services.decide(self.big.pk, self.s["officer2"], "approve")
        refused(self, "UPDATE loans SET status = 'approved' WHERE loan_id = %s", [self.big.pk], "two approvals")
        services.decide(self.big.pk, self.s["risk"], "approve")
        self.big.refresh_from_db()
        self.assertEqual(self.big.status, Loan.Status.APPROVED)

    def test_the_way_of_a_status_is_fixed(self):
        refused(self, "UPDATE loans SET status = 'disbursed' WHERE loan_id = %s", [self.small.pk], "cannot go from")
        refused(self, "UPDATE loans SET status = 'closed' WHERE loan_id = %s", [self.small.pk], "cannot go from")
        refused(self, "UPDATE loans SET status = 'applied' WHERE loan_id = %s", [self.loan_a.pk], "cannot go from")

    def test_the_amount_cannot_change_after_the_decision(self):
        refused(self, "UPDATE loans SET amount_kzt = 99999999 WHERE loan_id = %s", [self.loan_a.pk], "cannot change")
        with connection.cursor() as cursor:  # while the loan waits, the amount may change
            cursor.execute("UPDATE loans SET amount_kzt = 120000 WHERE loan_id = %s", [self.small.pk])

    def test_a_saved_loan_with_the_same_values_is_fine(self):
        self.loan_a.save()  # Django writes every column, also the amount: nothing really changes

    def test_only_a_loan_officer_or_risk_manager_decides_and_only_while_it_waits(self):
        sql = "INSERT INTO loan_decisions (loan_id, employee_id, decision, comment, decided_at) VALUES (%s, %s, 'approve', '', now())"
        refused(self, sql, [self.small.pk, self.s["collector"].pk], "Only a loan officer")
        refused(self, sql, [self.loan_b.pk, self.s["officer2"].pk], "not waiting")


class PaymentRuleTests(ApiBase):
    sql = "INSERT INTO payments (loan_id, amount_kzt, paid_at, bank_ref, created_at) VALUES (%s, 1000, %s, %s, now())"

    def test_a_payment_needs_a_disbursed_loan(self):
        applied = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        refused(self, self.sql, [applied.pk, timezone.localdate(), "DB-1"], "disbursed loan")

    def test_a_payment_cannot_be_dated_in_the_future(self):
        later = timezone.localdate() + timedelta(days=5)
        refused(self, self.sql, [self.loan_a.pk, later, "DB-2"], "future")

    def test_a_normal_payment_and_tomorrow_for_the_time_zone_are_fine(self):
        services.post_payment(self.loan_a.pk, 1000, timezone.localdate(), "DB-3")
        with connection.cursor() as cursor:
            cursor.execute(self.sql, [self.loan_a.pk, timezone.localdate() + timedelta(days=1), "DB-4"])
        self.assertTrue(Payment.objects.filter(bank_ref="DB-4").exists())


class ProductRuleTests(ApiBase):
    def create(self, **extra):
        body = {"name": "Odd", "rate_percent": "20", "min_amount_kzt": "1000", "max_amount_kzt": "5000",
                "min_term_months": 3, "max_term_months": 6, "early_repayment_fee_percent": "0", **extra}
        return self.as_user("admin").post("/api/products/", body, format="json")

    def test_a_good_product_is_created(self):
        self.assertEqual(self.create().status_code, 201)

    def test_the_api_refuses_a_negative_rate_a_zero_amount_and_a_zero_term(self):
        for field, value in (("rate_percent", "-5"), ("min_amount_kzt", "-100"), ("min_amount_kzt", "0"), ("min_term_months", 0)):
            body = self.assert_error(self.create(name=f"X{field}{value}", **{field: value}), 400, "validation_error")
            self.assertIn(field, body["fields"])

    def test_the_database_refuses_them_too(self):
        refused(self, "UPDATE loan_products SET rate_percent = -5 WHERE name = %s", [self.product.name], "product_rate_not_negative")
        refused(self, "UPDATE loan_products SET min_term_months = 0 WHERE name = %s", [self.product.name], "product_min_term_positive")
        self.assertGreaterEqual(LoanProduct.objects.get(pk=self.product.pk).rate_percent, Decimal("0"))
