"""Trust ladder: clean loans, levels, pause, the was_late memory, the rate discount and the API."""
from decimal import Decimal

from django.db import DatabaseError, transaction

from loans import services, trust
from loans.models import Installment, Loan

from .api_base import ApiBase
from .helpers import ago, closed_loan, make_active_loan, make_product, pay_off


class WasLateTests(ApiBase):
    def test_paying_on_the_due_date_is_on_time(self):
        loan = make_active_loan(self.s, self.boris, self.product, 200_000, 6, disbursed=ago(250))
        loan = pay_off(loan)
        self.assertEqual(loan.status, Loan.Status.CLOSED)
        self.assertFalse(loan.installments.filter(was_late=True).exists())

    def test_money_after_the_due_date_marks_was_late(self):
        loan = closed_loan(self.s, self.boris, self.product, late=True)
        self.assertEqual(loan.status, Loan.Status.CLOSED)
        self.assertTrue(loan.installments.filter(was_late=True).exists())

    def test_the_nightly_batch_marks_overdue_installments(self):
        services.refresh_installment_statuses()
        late = Installment.objects.filter(loan=self.loan_a, status=Installment.Status.LATE)
        self.assertTrue(late.exists())
        self.assertEqual(late.filter(was_late=False).count(), 0)
        self.assertFalse(Installment.objects.filter(loan=self.loan_b, was_late=True).exists())  # 20 days: not due yet

    def test_early_close_marks_installments_that_were_overdue(self):
        services.refresh_installment_statuses()
        quote = services.payoff_quote(self.loan_a)
        services.close_early(self.loan_a.pk, self.s["officer1"], quote["total_kzt"], ago(0), "EC-1")
        self.assertTrue(self.loan_a.installments.filter(was_late=True).exists())
        # the future installments of a loan closed early are not late
        self.assertTrue(self.loan_a.installments.filter(was_late=False).exists())

    def test_close_early_of_a_loan_with_nothing_overdue_stays_clean(self):
        quote = services.payoff_quote(self.loan_b)
        services.close_early(self.loan_b.pk, self.s["officer1"], quote["total_kzt"], ago(0), "EC-2")
        self.assertFalse(self.loan_b.installments.filter(was_late=True).exists())

    def test_the_database_forbids_true_to_false(self):
        services.refresh_installment_statuses()
        inst = Installment.objects.filter(was_late=True).first()
        with self.assertRaises(DatabaseError), transaction.atomic():
            Installment.objects.filter(pk=inst.pk).update(was_late=False)
        Installment.objects.filter(pk=inst.pk).update(paid_kzt=0)  # other changes are fine
        inst.refresh_from_db()
        self.assertTrue(inst.was_late)


class TrustLevelTests(ApiBase):
    def test_a_new_client_is_level_0(self):
        s = trust.trust_summary(self.boris)
        self.assertEqual((s["level"], s["name"], s["clean_loans"], s["paused"]), (0, "newcomer", 0, False))
        self.assertEqual((s["limit_kzt"], s["discount_percent"]), (Decimal("300000"), 0))
        self.assertEqual(s["next"]["level"], 1)
        self.assertEqual(len(s["ladder"]), 5)

    def test_clean_loans_climb_the_ladder(self):
        for n in range(2):
            closed_loan(self.s, self.boris, self.product)
        s = trust.trust_summary(self.boris)
        self.assertEqual((s["level"], s["name"], s["clean_loans"]), (2, "trusted", 2))
        self.assertEqual((s["limit_kzt"], s["discount_percent"]), (Decimal("1000000"), 2))

    def test_a_late_closed_loan_does_not_count(self):
        closed_loan(self.s, self.boris, self.product, late=True)
        s = trust.trust_summary(self.boris)
        self.assertEqual((s["level"], s["clean_loans"]), (0, 0))
        self.assertTrue(any("late payment" in line for line in s["lines"]))

    def test_open_loans_do_not_count(self):
        self.assertEqual(trust.trust_summary(self.boris)["clean_loans"], 0)  # loan_b is disbursed, not closed

    def test_what_if_is_capped_at_level_4(self):
        closed_loan(self.s, self.boris, self.product)
        s = trust.trust_summary(self.boris, extra=4)
        self.assertEqual((s["level"], s["name"], s["next"]), (4, "gold", None))
        self.assertEqual((s["limit_kzt"], s["discount_percent"]), (Decimal("3000000"), 4))
        self.assertTrue(any("top level" in line for line in s["lines"]))

    def test_an_overdue_installment_pauses_the_benefits(self):
        closed_loan(self.s, self.anna, self.product)
        services.refresh_installment_statuses()  # loan_a of Anna is overdue
        s = trust.trust_summary(self.anna)
        self.assertTrue(s["paused"])
        self.assertEqual(s["level"], 1)  # the level is shown ...
        self.assertEqual((s["limit_kzt"], s["discount_percent"], s["effective_level"]), (Decimal("0"), 0, 0))  # ... the benefits are 0
        # the what-if ignores the pause: closing loans on time means the overdue money was paid
        self.assertFalse(trust.trust_summary(self.anna, extra=1)["paused"])

    def test_discounted_rate_never_goes_below_one_percent(self):
        self.assertEqual(trust.discounted_rate("24.00", 2), Decimal("22.00"))
        self.assertEqual(trust.discounted_rate("3.00", 4), Decimal("1.00"))
        self.assertEqual(trust.discounted_rate("0.50", 4), Decimal("0.50"))  # never above the product rate


class TrustEffectTests(ApiBase):
    def test_level_0_changes_nothing(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        self.assertEqual(loan.rate_percent, Decimal("24.00"))
        self.assertNotIn("trust", loan.score_notes)

    def test_a_level_2_client_gets_a_lower_rate_and_a_note(self):
        for n in range(2):
            closed_loan(self.s, self.boris, self.product)
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        self.assertEqual(loan.rate_percent, Decimal("22.00"))
        self.assertIn("trust|2|2|0", loan.score_notes)
        self.assertTrue(any("Trust ladder level 2" in line for line in services.explain_notes(loan.score_notes)))

    def test_the_limit_is_advice_only(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 2_000_000, 12)  # limit is 300 000
        self.assertEqual(loan.status, Loan.Status.APPLIED)

    def test_a_paused_client_gets_no_discount(self):
        closed_loan(self.s, self.anna, self.product)
        services.refresh_installment_statuses()
        loan = services.create_loan(self.anna, self.s["officer1"], self.product, 100_000, 6)
        self.assertEqual(loan.rate_percent, Decimal("24.00"))
        self.assertNotIn("trust", loan.score_notes)

    def test_the_rate_floor_with_a_cheap_product(self):
        cheap = make_product("Cheap", rate="3")
        for n in range(4):
            closed_loan(self.s, self.boris, cheap)
        loan = services.create_loan(self.boris, self.s["officer1"], cheap, 100_000, 6)
        self.assertEqual(loan.rate_percent, Decimal("1.00"))


class TrustApiTests(ApiBase):
    def test_client_reads_own_ladder(self):
        d = self.as_user("anna").get("/api/my/trust/").json()
        # Anna's loan was disbursed 70 days ago and nothing is paid: she is overdue by the dates,
        # even though no payment and no nightly job refreshed the saved status. Benefits are paused.
        self.assertEqual((d["level"], d["name"], d["limit_kzt"], d["paused"]), (0, "newcomer", "0.00", True))
        self.assertEqual(d["ladder"][4]["limit_kzt"], "3000000.00")
        self.assertTrue(d["lines"])

    def test_what_if(self):
        d = self.as_user("anna").get("/api/my/trust/?extra=2").json()
        self.assertEqual((d["level"], d["extra"], d["discount_percent"]), (2, 2, 2))

    def test_bad_extra_is_refused(self):
        for bad in ("5", "-1", "x", "1.5"):
            r = self.as_user("anna").get(f"/api/my/trust/?extra={bad}")
            self.assert_error(r, 400, "validation_error")

    def test_staff_read_any_client(self):
        d = self.as_user("officer1").get(f"/api/clients/{self.boris.pk}/trust/").json()
        self.assertEqual(d["level"], 0)
        self.assert_error(self.as_user("officer1").get("/api/clients/999999/trust/"), 404)

    def test_the_lines_come_in_the_request_language(self):
        d = self.as_user("anna", lang="ru").get("/api/my/trust/").json()
        self.assertIn("Уровень", " ".join(d["lines"]))
        d = self.as_user("anna", lang="kk").get("/api/my/trust/").json()
        self.assertIn("деңгей", " ".join(d["lines"]))

    def test_menu_has_the_trust_page_only_for_clients(self):
        self.assertIn("trust", self.as_user("anna").get("/api/auth/me/").json()["menu"])
        self.assertNotIn("trust", self.as_user("officer1").get("/api/auth/me/").json()["menu"])
