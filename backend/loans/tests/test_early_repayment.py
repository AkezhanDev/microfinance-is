"""Early repayment: tests ER-T01 ... ER-T10 (see docs/REQUIREMENTS_EARLY_REPAYMENT.md and docs/TEST_CASES.md)."""
from decimal import Decimal

from django.test import override_settings
from django.utils import timezone

from loans import services
from loans.models import AuditLog, Installment, Loan, LoanBalance, Payment, PaymentIntent

from .api_base import ApiBase
from .helpers import ago, make_active_loan, make_product

TODAY = timezone.localdate


def sum_of(rows, field):
    return sum((getattr(r, field) for r in rows), Decimal("0"))


class EarlyRepaymentTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.officer = self.s["officer1"]
        self.fee1 = make_product("Fee1", fee="1")
        self.fee2 = make_product("Fee2", fee="2")

    def close_url(self, loan):
        return f"/api/loans/{loan.pk}/close-early/"

    def officer_close(self, loan, amount, ref, user="officer1"):
        return self.as_user(user).post(self.close_url(loan), {"amount_kzt": str(amount), "bank_ref": ref}, format="json")

    # ER-T01
    def test_er_t01_quote_on_a_fresh_loan(self):
        loan = make_active_loan(self.s, self.boris, self.fee1, 300_000, 6, disbursed=TODAY())
        quote = services.payoff_quote(loan)
        rows = list(loan.installments.all())
        self.assertEqual(quote["due_now_kzt"], Decimal("0.00"))  # nothing is due today
        self.assertEqual(quote["future_principal_kzt"], Decimal("300000.00"))
        self.assertEqual(quote["fee_kzt"], Decimal("3000.00"))  # 1% of the principal
        self.assertEqual(quote["saved_interest_kzt"], sum_of(rows, "interest_kzt"))  # all future interest
        self.assertEqual(quote["total_kzt"], Decimal("303000.00"))

    # ER-T02
    def test_er_t02_quote_with_overdue_installments(self):
        loan = self.loan_a  # 6 months, disbursed 70 days ago: two installments are due
        rows = list(loan.installments.order_by("number"))
        due = [r for r in rows if r.due_date <= TODAY()]
        future = [r for r in rows if r.due_date > TODAY()]
        quote = services.payoff_quote(loan)
        self.assertEqual(len(due), 2)
        self.assertEqual(quote["due_now_kzt"], sum_of(due, "amount_due_kzt"))  # principal + interest
        self.assertEqual(quote["future_principal_kzt"], sum_of(future, "principal_kzt"))  # principal only
        self.assertEqual(quote["saved_interest_kzt"], sum_of(future, "interest_kzt"))

    # ER-T03
    def test_er_t03_fee_by_product(self):
        zero = make_active_loan(self.s, self.boris, self.product, 300_000, 6, disbursed=TODAY())
        self.assertEqual(services.payoff_quote(zero)["fee_kzt"], Decimal("0.00"))
        rounding = make_product("Fee15", fee="1.5")
        odd = make_active_loan(self.s, self.boris, rounding, 333_333, 6, disbursed=TODAY())
        self.assertEqual(services.payoff_quote(odd)["fee_kzt"], Decimal("5000.00"))  # 4999.995 rounds half up
        two = make_active_loan(self.s, self.boris, self.fee2, 300_000, 6, disbursed=TODAY())
        self.assertEqual(services.payoff_quote(two)["fee_kzt"], Decimal("6000.00"))

    # ER-T04
    def test_er_t04_wrong_amount_is_refused_and_nothing_is_saved(self):
        loan = self.loan_a
        before = [(i.paid_kzt, i.amount_due_kzt, i.status) for i in loan.installments.order_by("number")]
        wrong = services.payoff_quote(loan)["total_kzt"] - Decimal("1")
        self.assert_error(self.officer_close(loan, wrong, "ER4"), 400, "rule_broken")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.DISBURSED)
        self.assertEqual(before, [(i.paid_kzt, i.amount_due_kzt, i.status) for i in loan.installments.order_by("number")])
        self.assertFalse(Payment.objects.filter(bank_ref="ER4").exists())
        self.assertFalse(AuditLog.objects.filter(action="loan.close_early").exists())

    # ER-T05
    def test_er_t05_bank_ref_is_required_and_unique(self):
        total = services.payoff_quote(self.loan_a)["total_kzt"]
        self.assert_error(self.officer_close(self.loan_a, total, ""), 400, "validation_error")
        self.assert_error(self.officer_close(self.loan_a, total, "   "), 400)  # spaces only
        # a reference that came from the bank import is used already
        services.post_payment(self.loan_b.pk, Decimal("1000"), TODAY(), "IMPORTED-1")
        r = self.officer_close(self.loan_a, total, "IMPORTED-1")
        self.assertIn("already used", self.assert_error(r, 400, "rule_broken")["detail"])
        self.assertEqual(self.officer_close(self.loan_a, total, "FRESH-1").status_code, 200)

    # ER-T06
    def test_er_t06_refused_when_the_loan_cannot_be_closed(self):
        applied = services.create_loan(self.boris, self.officer, self.product, 100_000, 6)
        self.assert_error(self.officer_close(applied, "1000", "ER6A"), 400, "rule_broken")  # not disbursed
        total = services.payoff_quote(self.loan_a)["total_kzt"]
        self.assertEqual(self.officer_close(self.loan_a, total, "ER6B").status_code, 200)
        self.assert_error(self.officer_close(self.loan_a, "1000", "ER6C"), 400, "rule_broken")  # already closed
        services.request_restructure(self.loan_b.pk, self.officer, 3)
        self.assert_error(self.officer_close(self.loan_b, "1000", "ER6D"), 400, "rule_broken")  # pending change

    # ER-T07
    def test_er_t07_success_in_one_transaction(self):
        loan = self.loan_a
        quote = services.payoff_quote(loan)
        payments = Payment.objects.count()
        r = self.officer_close(loan, quote["total_kzt"], "ER7")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "closed")
        self.assertEqual(Payment.objects.count(), payments + 1)
        payment = Payment.objects.get(bank_ref="ER7")
        self.assertEqual((payment.loan_id, payment.amount_kzt), (loan.pk, quote["total_kzt"]))
        rows = list(loan.installments.all())
        self.assertTrue(all(i.status == Installment.Status.PAID for i in rows))
        self.assertTrue(all(i.paid_kzt == i.amount_due_kzt for i in rows))
        future = [i for i in rows if i.due_date > TODAY()]
        self.assertTrue(all(i.interest_kzt == 0 for i in future))  # future interest is removed
        balance = LoanBalance.objects.get(loan_id=loan.pk)
        self.assertEqual((balance.balance, balance.overdue_amount), (Decimal("0.00"), Decimal("0.00")))
        self.assertEqual(AuditLog.objects.filter(action="loan.close_early", object_id=str(loan.pk)).count(), 1)

    # ER-T08
    def test_er_t08_only_the_loan_officer_may_use_the_officer_endpoint(self):
        total = services.payoff_quote(self.loan_a)["total_kzt"]
        for user in ("risk", "admin", "collector", "anna"):
            self.assert_error(self.officer_close(self.loan_a, total, f"ER8-{user}", user=user), 403)
        self.assertFalse(Payment.objects.filter(bank_ref__startswith="ER8").exists())
        self.assertEqual(self.officer_close(self.loan_a, total, "ER8-ok").status_code, 200)

    # ER-T09
    def test_er_t09_client_pays_the_next_payment_once(self):
        anna = self.as_user("anna")
        # only for the own loan
        self.assert_error(anna.post(f"/api/loans/{self.loan_b.pk}/pay-intent/", {"kind": "installment"}, format="json"), 403)
        intent = anna.post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "installment"}, format="json").json()
        self.assertEqual(intent["status"], "pending")
        self.assertRegex(intent["code"], r"^MB-[A-Z0-9]{12}$")
        first = anna.post(f"/api/mock-bank/{intent['code']}/confirm/").json()
        again = anna.post(f"/api/mock-bank/{intent['code']}/confirm/").json()  # double confirm
        self.assertEqual((first["result"], again["result"]), ("paid", "paid"))
        self.assertEqual(Payment.objects.filter(bank_ref=intent["code"]).count(), 1)
        self.assertEqual(Decimal(first["amount_kzt"]), Payment.objects.get(bank_ref=intent["code"]).amount_kzt)
        self.assertEqual(Installment.objects.filter(loan=self.loan_a, status=Installment.Status.PAID).count(), 3)

    # ER-T10
    def test_er_t10_client_closes_the_loan_early_through_the_demo_bank(self):
        anna = self.as_user("anna")
        intent = anna.post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "early_close"}, format="json").json()
        self.assertEqual(Decimal(intent["amount_kzt"]), services.payoff_quote(self.loan_a)["total_kzt"])
        done = anna.post(f"/api/mock-bank/{intent['code']}/confirm/").json()
        self.assertEqual(done["result"], "paid")
        self.loan_a.refresh_from_db()
        self.assertEqual(self.loan_a.status, Loan.Status.CLOSED)
        log = AuditLog.objects.get(action="loan.close_early", object_id=str(self.loan_a.pk))
        self.assertIn("via demo bank", log.detail)
        self.assertEqual(log.user.username, "anna")

    def test_er_t10_changed_quote_expires_the_request_and_nothing_is_paid(self):
        anna = self.as_user("anna")
        intent = anna.post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "early_close"}, format="json").json()
        # the quote changes: somebody pays an installment before the client confirms
        services.post_payment(self.loan_a.pk, Decimal("1000"), TODAY(), "OTHER-1")
        payments = Payment.objects.count()
        done = anna.post(f"/api/mock-bank/{intent['code']}/confirm/").json()
        self.assertEqual((done["result"], done["status"]), ("expired", "expired"))
        self.assertIn("changed", done["reason"])
        self.assertEqual(Payment.objects.count(), payments)
        self.loan_a.refresh_from_db()
        self.assertEqual(self.loan_a.status, Loan.Status.DISBURSED)
        again = anna.post(f"/api/mock-bank/{intent['code']}/confirm/").json()  # still expired, still nothing paid
        self.assertEqual(again["result"], "expired")

    def test_er_t10_demo_bank_switched_off_answers_404(self):
        anna = self.as_user("anna")
        intent = anna.post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "installment"}, format="json").json()
        with override_settings(MOCK_BANK_ENABLED=False):
            code = intent["code"]
            self.assert_error(anna.post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "installment"}, format="json"), 404)
            self.assert_error(anna.get(f"/api/mock-bank/{code}/"), 404)
            self.assert_error(anna.post(f"/api/mock-bank/{code}/confirm/"), 404)
            self.assert_error(anna.post(f"/api/mock-bank/{code}/cancel/"), 404)
            detail = anna.get(f"/api/loans/{self.loan_a.pk}/").json()
            self.assertFalse(detail["can_pay_online"] or detail["can_close_online"])  # buttons are hidden
        self.assertEqual(PaymentIntent.objects.get(code=intent["code"]).status, "pending")
