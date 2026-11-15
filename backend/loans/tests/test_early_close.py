"""Closing a loan before the end of the term (early repayment)."""
from decimal import Decimal

from django.utils import timezone

from loans import services
from loans.models import AuditLog, Installment, Loan, Payment

from .api_base import ApiBase


class EarlyCloseTests(ApiBase):
    def quote(self, loan=None):
        return services.payoff_quote(loan or self.loan_a)

    def close(self, user="officer1", loan=None, amount=None, ref="BANK-EARLY-1", **extra):
        loan = loan or self.loan_a
        body = {"amount_kzt": str(amount if amount is not None else self.quote(loan)["total_kzt"]),
                "bank_ref": ref, **extra}
        return self.as_user(user).post(f"/api/loans/{loan.pk}/close-early/", body, format="json")

    def test_quote_adds_up(self):
        q = self.quote()
        self.assertEqual(q["total_kzt"], q["due_now_kzt"] + q["future_principal_kzt"] + q["fee_kzt"])
        self.assertGreater(q["saved_interest_kzt"], 0)
        self.assertGreater(q["due_now_kzt"], 0)  # two installments are already due, nothing paid yet

    def test_quote_is_smaller_than_the_whole_remaining_debt(self):
        self.assertLess(self.quote()["total_kzt"], services.remaining_debt(self.loan_a))

    def test_fee_is_a_percent_of_future_principal(self):
        self.product.early_repayment_fee_percent = Decimal("2.00")
        self.product.save()
        q = self.quote()
        self.assertEqual(q["fee_kzt"], services.money(q["future_principal_kzt"] * Decimal("0.02")))

    def test_close_early_closes_the_loan(self):
        r = self.close()
        self.assertEqual(r.status_code, 200, r.content[:300])
        data = r.json()
        self.assertEqual(data["status"], "closed")
        self.assertFalse(data["can_close_early"])
        self.loan_a.refresh_from_db()
        self.assertEqual(self.loan_a.status, Loan.Status.CLOSED)
        self.assertEqual(services.remaining_debt(self.loan_a), 0)
        self.assertFalse(Installment.objects.filter(loan=self.loan_a).exclude(status="paid").exists())
        self.assertEqual(Payment.objects.filter(loan=self.loan_a, bank_ref="BANK-EARLY-1").count(), 1)

    def test_future_interest_is_dropped(self):
        before = sum(i.interest_kzt for i in self.loan_a.installments.all())
        saved = self.quote()["saved_interest_kzt"]
        self.close()
        after = sum(i.interest_kzt for i in Installment.objects.filter(loan=self.loan_a))
        self.assertEqual(before - after, saved)

    def test_payment_equals_the_quote_and_is_audited(self):
        total = self.quote()["total_kzt"]
        self.close()
        self.assertEqual(Payment.objects.get(bank_ref="BANK-EARLY-1").amount_kzt, total)
        self.assertTrue(AuditLog.objects.filter(action="loan.close_early").exists())

    def test_wrong_amount_is_refused(self):
        total = self.quote()["total_kzt"]
        for bad in (total - 1, total + 1):
            body = self.assert_error(self.close(amount=bad), 400, "rule_broken")
            self.assertIn("exactly", body["detail"])
        self.loan_a.refresh_from_db()
        self.assertEqual(self.loan_a.status, Loan.Status.DISBURSED)
        self.assertFalse(Payment.objects.filter(bank_ref="BANK-EARLY-1").exists())

    def test_only_the_loan_officer_can_do_it(self):
        for user in ("risk", "collector", "admin"):
            self.assert_error(self.close(user=user), 403)
        self.assert_error(self.as_user().post(f"/api/loans/{self.loan_a.pk}/close-early/", {}, format="json"), 403)
        self.loan_a.refresh_from_db()
        self.assertEqual(self.loan_a.status, Loan.Status.DISBURSED)

    def test_bank_reference_is_required_and_unique(self):
        r = self.as_user("officer1").post(f"/api/loans/{self.loan_a.pk}/close-early/",
                                          {"amount_kzt": "1000"}, format="json")
        self.assertIn("bank_ref", self.assert_error(r, 400, "validation_error")["fields"])
        Payment.objects.create(loan=self.loan_b, amount_kzt=1000, paid_at=timezone.localdate(), bank_ref="USED-1")
        self.assert_error(self.close(ref="USED-1"), 400, "rule_broken")

    def test_closed_loan_cannot_be_closed_again(self):
        self.assertEqual(self.close().status_code, 200)
        self.assert_error(self.close(ref="BANK-EARLY-2", amount="1000"), 400, "rule_broken")

    def test_pending_restructuring_blocks_it(self):
        self.as_user("officer1").post(f"/api/loans/{self.loan_a.pk}/restructure/",
                                      {"new_term_months": 8, "comment": ""}, format="json")
        self.assert_error(self.close(), 400, "rule_broken")

    def test_date_in_the_future_is_refused(self):
        future = (timezone.localdate() + timezone.timedelta(days=3)).isoformat()
        self.assert_error(self.close(paid_at=future), 400, "rule_broken")

    def test_detail_shows_flags_and_quote(self):
        d = self.as_user("officer1").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertTrue(d["can_close_early"])
        self.assertEqual(d["payoff"]["total_kzt"], str(self.quote()["total_kzt"]))
        d = self.as_user("risk").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertFalse(d["can_close_early"])
        self.assertIsNotNone(d["payoff"])
        # The client sees the quote of its own loan (but cannot use the officer endpoint).
        d = self.as_user("anna").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertEqual(d["payoff"]["total_kzt"], str(self.quote()["total_kzt"]))
        self.assertFalse(d["can_close_early"])

    def test_message_is_translated(self):
        r = self.as_user("officer1", lang="ru").post(f"/api/loans/{self.loan_a.pk}/close-early/",
                                                     {"amount_kzt": "1000", "bank_ref": "R1"}, format="json")
        self.assertIn("ровно", r.json()["detail"])
        r = self.as_user("officer1", lang="kk").post(f"/api/loans/{self.loan_a.pk}/close-early/",
                                                     {"amount_kzt": "1000", "bank_ref": "R1"}, format="json")
        self.assertIn("дәл", r.json()["detail"])
