"""Days to the next payment and the principal progress (client dashboard, loan page, charts)."""
from datetime import timedelta
from decimal import Decimal

from loans import services
from loans.api import present
from loans.models import Installment, Loan

from .api_base import ApiBase
from .helpers import ago, closed_loan, make_active_loan


class DueInfoTests(ApiBase):
    def first(self, loan):
        return loan.installments.order_by("number").first()

    def test_a_payment_in_the_future_counts_the_days(self):
        inst = self.first(self.loan_b)
        days, date = present.due_info(self.loan_b, today=inst.due_date - timedelta(days=9))
        self.assertEqual((days, date), (9, inst.due_date.isoformat()))

    def test_due_today_is_zero(self):
        inst = self.first(self.loan_b)
        self.assertEqual(present.due_info(self.loan_b, today=inst.due_date)[0], 0)

    def test_an_overdue_installment_gives_negative_days(self):
        inst = self.first(self.loan_a)  # disbursed 70 days ago: the first installment is long overdue
        days, _date = present.due_info(self.loan_a)
        self.assertEqual(days, (inst.due_date - ago(0)).days)
        self.assertLess(days, 0)

    def test_one_day_late_is_minus_one(self):
        inst = self.first(self.loan_b)
        self.assertEqual(present.due_info(self.loan_b, today=inst.due_date + timedelta(days=1))[0], -1)

    def test_paying_the_overdue_installments_moves_to_the_next_one(self):
        for inst in list(self.loan_a.installments.order_by("number"))[:2]:
            services.post_payment(self.loan_a.pk, inst.amount_due_kzt, ago(0), f"DUE-{inst.number}", None)
        days, date = present.due_info(self.loan_a)
        third = self.loan_a.installments.get(number=3)
        self.assertEqual((days > 0, date), (True, third.due_date.isoformat()))

    def test_a_part_payment_keeps_the_same_installment(self):
        inst = self.first(self.loan_b)
        services.post_payment(self.loan_b.pk, inst.amount_due_kzt / 2, ago(0), "DUE-HALF", None)
        self.assertEqual(present.due_info(self.loan_b)[1], inst.due_date.isoformat())

    def test_the_last_installment_is_the_next_payment_when_the_others_are_paid(self):
        loan = make_active_loan(self.s, self.anna, self.product, 120_000, 3, disbursed=ago(40))
        for inst in list(loan.installments.order_by("number"))[:2]:
            services.post_payment(loan.pk, inst.amount_due_kzt, ago(0), f"LAST-{inst.number}", None)
        self.assertEqual(present.due_info(loan)[1], loan.installments.get(number=3).due_date.isoformat())

    def test_restructured_installments_are_skipped(self):
        Installment.objects.filter(loan=self.loan_b, number=1).update(status=Installment.Status.RESTRUCTURED)
        self.assertEqual(present.due_info(self.loan_b)[1], self.loan_b.installments.get(number=2).due_date.isoformat())

    def test_a_closed_loan_or_a_loan_without_a_plan_has_nothing_due(self):
        closed = closed_loan(self.s, self.anna, self.product)
        self.assertEqual(present.due_info(Loan.objects.get(pk=closed.pk)), (None, None))
        applied = services.create_loan(self.anna, self.s["officer1"], self.product, 100_000, 3)
        self.assertEqual(present.due_info(applied), (None, None))
        services.decide(applied.pk, self.s["officer2"], "approve")
        self.assertEqual(present.due_info(Loan.objects.get(pk=applied.pk)), (None, None))  # approved: no plan yet

    def test_the_api_gives_the_same_values_on_the_loan_page_the_dashboard_and_for_staff(self):
        days, date = present.due_info(self.loan_a)
        page = self.as_user("anna").get(f"/api/loans/{self.loan_a.pk}/").json()
        card = next(c for c in self.as_user("anna").get("/api/dashboard/").json()["my_loans"] if c["id"] == self.loan_a.pk)
        staff = self.as_user("officer1").get(f"/api/loans/{self.loan_a.pk}/").json()
        for data in (page, card, staff):
            self.assertEqual((data["days_to_next_payment"], data["next_payment_due_date"]), (days, date))
        self.assertIsInstance(page["days_to_next_payment"], int)
        self.assertIsInstance(page["next_payment_due_date"], str)

    def test_loans_that_are_not_active_have_null_fields_in_the_api(self):
        applied = services.create_loan(self.anna, self.s["officer1"], self.product, 100_000, 3)
        page = self.as_user("anna").get(f"/api/loans/{applied.pk}/").json()
        self.assertEqual((page["days_to_next_payment"], page["next_payment_due_date"], page["principal"]), (None, None, None))


class PrincipalProgressTests(ApiBase):
    def progress(self, loan):
        return self.as_user("officer1").get(f"/api/loans/{loan.pk}/").json()["principal"]

    def test_a_loan_with_no_payment_has_everything_left(self):
        self.assertEqual(self.progress(self.loan_b), {"total_kzt": "200000.00", "paid_kzt": "0.00", "left_kzt": "200000.00"})

    def test_money_for_an_installment_counts_against_its_principal_first_like_the_payoff_quote(self):
        services.post_payment(self.loan_b.pk, Decimal("1000"), ago(0), "PRIN-1", None)
        data = self.progress(self.loan_b)
        self.assertEqual((data["paid_kzt"], data["left_kzt"]), ("1000.00", "199000.00"))

    def test_principal_left_is_the_same_number_as_in_the_payoff_quote(self):
        services.post_payment(self.loan_b.pk, Decimal("1000"), ago(0), "PRIN-2", None)  # all installments of loan_b are still ahead
        page = self.as_user("officer1").get(f"/api/loans/{self.loan_b.pk}/").json()
        self.assertEqual(page["principal"]["left_kzt"], page["payoff"]["future_principal_kzt"])

    def test_after_a_restructuring_the_left_principal_is_the_remaining_debt(self):
        before = self.as_user("officer1").get(f"/api/loans/{self.loan_b.pk}/").json()
        change = services.request_restructure(self.loan_b.pk, self.s["officer1"], 6)
        services.decide_restructure(change.pk, self.s["risk"], True)
        page = self.as_user("officer1").get(f"/api/loans/{self.loan_b.pk}/").json()
        # Nothing was due yet: the principal stays the principal, the future interest stays interest.
        self.assertEqual(page["principal"]["left_kzt"], before["principal"]["left_kzt"])
        self.assertEqual(page["principal"]["total_kzt"], before["principal"]["total_kzt"])
        self.assertEqual(page["principal"]["paid_kzt"], "0.00")
        self.assertEqual(page["balance"]["balance"], before["balance"]["balance"])

    def test_a_full_installment_pays_its_whole_principal(self):
        inst = self.loan_b.installments.order_by("number").first()
        services.post_payment(self.loan_b.pk, inst.amount_due_kzt, ago(0), "PRIN-3", None)
        self.assertEqual(self.progress(self.loan_b)["paid_kzt"], str(inst.principal_kzt))

    def test_a_closed_loan_has_nothing_left(self):
        closed = closed_loan(self.s, self.anna, self.product)
        data = self.progress(closed)
        self.assertEqual((data["left_kzt"], data["paid_kzt"] == data["total_kzt"]), ("0.00", True))

    def test_an_early_closed_loan_has_nothing_left(self):
        quote = services.payoff_quote(self.loan_b)
        services.close_early(self.loan_b.pk, self.s["officer1"], quote["total_kzt"], ago(0), "PRIN-EC")
        self.assertEqual(self.progress(self.loan_b)["left_kzt"], "0.00")

    def test_total_is_the_loan_amount(self):
        self.assertEqual(self.progress(self.loan_a)["total_kzt"], "300000.00")
