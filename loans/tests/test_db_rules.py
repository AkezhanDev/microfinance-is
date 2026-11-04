"""Rules that live in the database. We try to break them with raw SQL, no Django code."""
from django.db import DatabaseError, connection, transaction
from django.test import TestCase

from loans import services
from loans.models import Loan, LoanDecision, Payment

from .helpers import ago, make_active_loan, make_client, make_product, make_staff


def run(sql, params=None):
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        return cur.rowcount


class DatabaseRuleTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client_obj = make_client(income=5_000_000)
        self.loan = make_active_loan(self.s, self.client_obj, make_product(), 300_000, 6, disbursed=ago(40))
        services.post_payment(self.loan.pk, 1000, ago(2), "DB-1")

    def blocked(self, sql, params=None):
        with self.assertRaises(DatabaseError), transaction.atomic():
            run(sql, params)

    def test_decisions_cannot_be_updated_or_deleted(self):
        self.blocked("UPDATE loan_decisions SET decision = 'reject'")
        self.blocked("DELETE FROM loan_decisions")
        self.assertEqual(LoanDecision.objects.filter(decision="approve").count(), 1)

    def test_payments_cannot_be_updated_or_deleted(self):
        self.blocked("UPDATE payments SET amount_kzt = 1")
        self.blocked("DELETE FROM payments")
        self.assertEqual(Payment.objects.get().amount_kzt, 1000)

    def test_self_decision_is_blocked_by_the_database(self):
        loan = services.create_loan(self.client_obj, self.s["officer1"], make_product("Other"), 100_000, 3)
        self.blocked(
            "INSERT INTO loan_decisions (loan_id, employee_id, decision, comment, decided_at) "
            "VALUES (%s, %s, 'approve', '', now())",
            [loan.pk, self.s["officer1"].pk],
        )
        self.assertEqual(loan.decisions.count(), 0)

    def test_installment_cannot_be_overpaid(self):
        self.blocked("UPDATE installments SET paid_kzt = amount_due_kzt + 1")

    def test_payment_amount_must_be_positive(self):
        self.blocked(
            "INSERT INTO payments (loan_id, amount_kzt, paid_at, bank_ref, created_at) "
            "VALUES (%s, -5, current_date, 'NEG', now())",
            [self.loan.pk],
        )

    def test_restructure_needs_two_different_people(self):
        change = services.request_restructure(self.loan.pk, self.s["officer1"], 4)
        self.blocked(
            "UPDATE loan_changes SET decided_by_id = requested_by_id WHERE change_id = %s", [change.pk]
        )

    def test_balance_view_is_calculated_from_installments(self):
        row = run("SELECT 1 FROM loan_balances WHERE loan_id = %s", [self.loan.pk])
        self.assertEqual(row, 1)
        with connection.cursor() as cur:
            cur.execute("SELECT total_paid, balance, total_due FROM loan_balances WHERE loan_id = %s", [self.loan.pk])
            paid, balance, due = cur.fetchone()
        self.assertEqual(paid, 1000)
        self.assertEqual(balance, due - paid)

    def test_collector_view_shows_only_name_phone_and_amounts(self):
        with connection.cursor() as cur:
            cur.execute("SELECT * FROM collector_late_list")
            cols = [c[0] for c in cur.description]
            rows = cur.fetchall()
        self.assertEqual(cols, ["loan_id", "full_name", "phone", "overdue_amount", "days_past_due"])
        self.assertEqual(len(rows), 1)
