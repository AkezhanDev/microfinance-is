from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from loans import services
from unittest import mock

from loans.models import Installment, Loan, LoanChange, Payment, Role

from .helpers import ago, make_active_loan, make_client, make_employee, make_product, make_staff


class ScheduleMathTests(TestCase):
    def test_annuity_payment_known_value(self):
        # 1 000 000 at 24% for 12 months: a classic annuity, about 94 560.
        pay = services.annuity_payment(Decimal("1000000"), Decimal("24"), 12)
        self.assertEqual(round(pay), 94560)

    def test_schedule_adds_up_to_the_loan_amount(self):
        rows = services.annuity_schedule(Decimal("500000"), Decimal("24"), 12, date(2026, 1, 15))
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(r["principal"] for r in rows), Decimal("500000.00"))
        self.assertEqual(rows[0]["due_date"], date(2026, 2, 15))
        for r in rows:
            self.assertEqual(r["principal"] + r["interest"], r["due"])

    def test_zero_rate(self):
        rows = services.annuity_schedule(Decimal("120000"), Decimal("0"), 4, date(2026, 1, 31))
        self.assertEqual([r["due"] for r in rows], [Decimal("30000.00")] * 4)

    def test_add_months_at_month_end(self):
        self.assertEqual(services.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))


class ScoringTests(TestCase):
    def setUp(self):
        self.product = make_product()

    def test_low_payment_gives_full_score(self):
        client = make_client(income=1_000_000)
        score, notes = services.score_application(client, Decimal("100000"), 12, Decimal("24"))
        self.assertEqual(score, 100)
        self.assertIn("(ok, 0 points lost)", services.explain_notes(notes)[0])

    def test_heavy_payment_loses_points_and_explains(self):
        client = make_client(income=100_000)
        score, notes = services.score_application(client, Decimal("1000000"), 12, Decimal("24"))
        self.assertEqual(score, 60)
        self.assertIn("(over 50%): -40 points", services.explain_notes(notes)[0])

    def test_no_income(self):
        client = make_client(income=0)
        score, notes = services.score_application(client, Decimal("100000"), 12, Decimal("24"))
        self.assertEqual(score, 70)
        self.assertEqual(services.explain_notes(notes), ["Monthly income is not filled in: -30 points"])

    def test_risk_band(self):
        self.assertEqual(services.risk_band(90), "low")
        self.assertEqual(services.risk_band(50), "medium")
        self.assertEqual(services.risk_band(10), "high")


class CreateLoanTests(TestCase):
    def setUp(self):
        self.staff = make_staff()
        self.client_obj = make_client()
        self.product = make_product(lo=100_000, hi=1_000_000, tmin=3, tmax=12)

    def test_rate_comes_from_the_product(self):
        loan = services.create_loan(self.client_obj, self.staff["officer1"], self.product, 200_000, 6)
        self.assertEqual(loan.rate_percent, self.product.rate_percent)
        self.assertEqual(loan.status, Loan.Status.APPLIED)
        self.assertIsNotNone(loan.score)

    def test_amount_outside_product_limits(self):
        with self.assertRaises(services.ServiceError):
            services.create_loan(self.client_obj, self.staff["officer1"], self.product, 50_000, 6)
        with self.assertRaises(services.ServiceError):
            services.create_loan(self.client_obj, self.staff["officer1"], self.product, 2_000_000, 6)

    def test_term_outside_product_limits(self):
        with self.assertRaises(services.ServiceError):
            services.create_loan(self.client_obj, self.staff["officer1"], self.product, 200_000, 24)


class ApprovalRulesTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client_obj = make_client(income=5_000_000)
        self.product = make_product()

    def new_loan(self, amount):
        return services.create_loan(self.client_obj, self.s["officer1"], self.product, amount, 12)

    def test_creator_cannot_decide_on_own_loan(self):
        loan = self.new_loan(300_000)
        with self.assertRaises(services.ServiceError):
            services.decide(loan.pk, self.s["officer1"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPLIED)

    def test_small_loan_needs_one_approval(self):
        loan = self.new_loan(300_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)

    def test_exactly_one_million_needs_one_approval(self):
        loan = self.new_loan(1_000_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)

    def test_big_loan_needs_two_approvals_and_one_is_the_risk_manager(self):
        loan = self.new_loan(1_500_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPLIED)  # one approval is not enough
        self.assertTrue(services.approval_state(loan)["missing_risk"])
        services.decide(loan.pk, self.s["risk"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)

    def test_two_officers_without_risk_manager_do_not_approve_big_loan(self):
        third = make_employee("officer3", Role.LOAN_OFFICER)
        loan = self.new_loan(1_500_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        services.decide(loan.pk, third, "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPLIED)
        services.decide(loan.pk, self.s["risk"], "approve")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)

    def test_one_reject_closes_the_application(self):
        loan = self.new_loan(300_000)
        services.decide(loan.pk, self.s["risk"], "reject", "too risky")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.REJECTED)

    def test_same_person_cannot_decide_twice(self):
        loan = self.new_loan(1_500_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        with self.assertRaises(services.ServiceError):
            services.decide(loan.pk, self.s["officer2"], "approve")

    def test_collector_and_admin_cannot_decide(self):
        loan = self.new_loan(300_000)
        for who in ("collector", "admin"):
            with self.assertRaises(services.ServiceError):
                services.decide(loan.pk, self.s[who], "approve")

    def test_cannot_decide_when_not_waiting(self):
        loan = self.new_loan(300_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        with self.assertRaises(services.ServiceError):
            services.decide(loan.pk, self.s["risk"], "reject")


class DisburseTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client_obj = make_client(income=5_000_000)
        self.product = make_product()

    def test_disburse_creates_the_payment_plan(self):
        loan = make_active_loan(self.s, self.client_obj, self.product, 300_000, 6)
        self.assertEqual(loan.status, Loan.Status.DISBURSED)
        self.assertEqual(loan.installments.count(), 6)
        self.assertEqual(loan.installments.first().number, 1)

    def test_only_approved_loan_can_be_disbursed(self):
        loan = services.create_loan(self.client_obj, self.s["officer1"], self.product, 300_000, 6)
        with self.assertRaises(services.ServiceError):
            services.disburse(loan.pk, self.s["admin"].user)

    def test_disburse_twice_is_blocked(self):
        loan = make_active_loan(self.s, self.client_obj, self.product)
        with self.assertRaises(services.ServiceError):
            services.disburse(loan.pk, self.s["admin"].user)
        self.assertEqual(loan.installments.count(), 6)

    def test_disburse_rolls_back_when_the_last_step_fails(self):
        """Status and payment plan are saved first. If the audit step fails, ALL must be undone."""
        loan = services.create_loan(self.client_obj, self.s["officer1"], self.product, 300_000, 6)
        services.decide(loan.pk, self.s["officer2"], "approve")
        with mock.patch("loans.services.audit", side_effect=RuntimeError("audit is down")):
            with self.assertRaises(RuntimeError):
                services.disburse(loan.pk, self.s["admin"].user)
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)
        self.assertIsNone(loan.disbursed_at)
        self.assertEqual(loan.installments.count(), 0)


class PaymentTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client_obj = make_client(income=5_000_000)
        self.product = make_product()
        self.loan = make_active_loan(
            self.s, self.client_obj, self.product, 300_000, 6, disbursed=ago(100)
        )

    def inst(self, n):
        return self.loan.installments.get(number=n)

    def test_payment_goes_to_the_oldest_installment_first(self):
        first = self.inst(1)
        services.post_payment(self.loan.pk, first.amount_due_kzt + Decimal("1000"), ago(60), "B-1")
        self.assertEqual(self.inst(1).status, Installment.Status.PAID)
        self.assertEqual(self.inst(2).paid_kzt, Decimal("1000.00"))

    def test_late_status_and_balance_view(self):
        services.refresh_installment_statuses()
        late = self.loan.installments.filter(status=Installment.Status.LATE).count()
        self.assertGreaterEqual(late, 3)
        bal = services.loan_balance(self.loan)
        self.assertGreater(bal.days_past_due, 60)
        self.assertGreater(bal.overdue_amount, 0)

    def test_payment_removes_lateness(self):
        for inst in list(self.loan.installments.all()):
            if inst.due_date < ago(0):
                services.post_payment(self.loan.pk, inst.amount_due_kzt, inst.due_date, f"B-{inst.number}")
        bal = services.loan_balance(self.loan)
        self.assertEqual(bal.days_past_due, 0)
        self.assertEqual(bal.overdue_amount, 0)

    def test_full_payment_closes_the_loan(self):
        total = services.remaining_debt(self.loan)
        services.post_payment(self.loan.pk, total, ago(1), "B-ALL")
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, Loan.Status.CLOSED)
        self.assertEqual(services.loan_balance(self.loan).balance, 0)

    def test_overpayment_is_refused(self):
        total = services.remaining_debt(self.loan)
        with self.assertRaises(services.ServiceError):
            services.post_payment(self.loan.pk, total + 1, ago(1), "B-BIG")
        self.assertEqual(Payment.objects.count(), 0)

    def test_future_date_zero_amount_and_unknown_status(self):
        with self.assertRaises(services.ServiceError):
            services.post_payment(self.loan.pk, 1000, ago(-3), "B-F")
        with self.assertRaises(services.ServiceError):
            services.post_payment(self.loan.pk, 0, ago(1), "B-Z")
        other = services.create_loan(self.client_obj, self.s["officer1"], self.product, 100_000, 3)
        with self.assertRaises(services.ServiceError):
            services.post_payment(other.pk, 1000, ago(1), "B-N")

    def test_same_bank_ref_cannot_be_saved_twice(self):
        services.post_payment(self.loan.pk, 1000, ago(1), "B-DUP")
        with self.assertRaises(IntegrityError), transaction.atomic():
            services.post_payment(self.loan.pk, 1000, ago(1), "B-DUP")
        self.assertEqual(Payment.objects.filter(bank_ref="B-DUP").count(), 1)

    def test_par30_counts_only_loans_more_than_30_days_late(self):
        client2 = make_client("Second", income=5_000_000)
        ok_loan = make_active_loan(self.s, client2, self.product, 200_000, 6, disbursed=ago(10))
        summary = services.portfolio_summary()
        self.assertEqual(summary["active_loans"], 2)
        self.assertEqual(summary["late_loans"], 1)
        self.assertGreater(summary["par30_percent"], 0)
        self.assertLess(summary["par30_percent"], 100)
        outstanding = services.remaining_debt(self.loan) + services.remaining_debt(ok_loan)
        self.assertEqual(summary["outstanding"], outstanding)


class RestructuringTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client_obj = make_client(income=5_000_000)
        self.loan = make_active_loan(
            self.s, self.client_obj, make_product(), 600_000, 6, disbursed=ago(100)
        )
        first = self.loan.installments.get(number=1)
        services.post_payment(self.loan.pk, first.amount_due_kzt, first.due_date, "R-1")
        self.debt_before = services.remaining_debt(self.loan)

    def test_only_officer_can_ask_and_only_risk_manager_can_decide(self):
        with self.assertRaises(services.ServiceError):
            services.request_restructure(self.loan.pk, self.s["risk"], 8)
        change = services.request_restructure(self.loan.pk, self.s["officer1"], 8, "hard time")
        for who in ("officer1", "officer2", "collector", "admin"):
            with self.assertRaises(services.ServiceError):
                services.decide_restructure(change.pk, self.s[who], True)

    def test_second_request_while_pending_is_blocked(self):
        services.request_restructure(self.loan.pk, self.s["officer1"], 8)
        with self.assertRaises(services.ServiceError):
            services.request_restructure(self.loan.pk, self.s["officer1"], 9)

    def test_approved_change_keeps_loan_id_and_total_debt(self):
        change = services.request_restructure(self.loan.pk, self.s["officer1"], 8)
        services.decide_restructure(change.pk, self.s["risk"], True)
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, Loan.Status.DISBURSED)
        self.assertEqual(services.remaining_debt(self.loan), self.debt_before)
        new = self.loan.installments.filter(status=Installment.Status.PENDING)
        self.assertEqual(new.count(), 8)
        self.assertEqual(
            self.loan.installments.filter(status=Installment.Status.RESTRUCTURED).count(), 5
        )
        self.assertEqual(LoanChange.objects.get(pk=change.pk).status, LoanChange.Status.APPROVED)
        # The balance view still shows the same debt.
        self.assertEqual(services.loan_balance(self.loan).balance, self.debt_before)

    def test_rejected_change_does_not_touch_the_plan(self):
        before = list(self.loan.installments.values_list("number", "amount_due_kzt", "status"))
        change = services.request_restructure(self.loan.pk, self.s["officer1"], 8)
        services.decide_restructure(change.pk, self.s["risk"], False)
        after = list(self.loan.installments.values_list("number", "amount_due_kzt", "status"))
        self.assertEqual(before, after)

    def test_loan_can_be_paid_to_the_end_after_restructuring(self):
        change = services.request_restructure(self.loan.pk, self.s["officer1"], 2)
        services.decide_restructure(change.pk, self.s["risk"], True)
        services.post_payment(self.loan.pk, services.remaining_debt(self.loan), ago(0), "R-END")
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, Loan.Status.CLOSED)
