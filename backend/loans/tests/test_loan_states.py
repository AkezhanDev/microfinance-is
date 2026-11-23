"""The loan page and the dashboard for each status: which flags every role gets (bug B1, status cards)."""
from loans import services
from loans.models import Loan

from .api_base import ApiBase
from .helpers import closed_loan


class LoanStateTests(ApiBase):
    def new_loan(self, amount=300_000):
        return services.create_loan(self.anna, self.s["officer1"], self.product, amount, 6)

    def page(self, user, loan):
        response = self.as_user(user).get(f"/api/loans/{loan.pk}/")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_applied_client_sees_only_the_approval_numbers(self):
        loan = self.new_loan(1_500_000)  # over 1 000 000: two approvals
        data = self.page("anna", loan)
        self.assertEqual(data["status"], "applied")
        self.assertEqual(data["review_progress"], {"have": 0, "need": 2})
        self.assertFalse(data["awaiting_disbursement"])
        self.assertIsNone(data["score"])
        self.assertEqual(data["decisions"], [])
        services.decide(loan.pk, self.s["officer2"], "approve", "private comment")
        data = self.page("anna", loan)
        self.assertEqual(data["review_progress"], {"have": 1, "need": 2})
        self.assertNotIn("private comment", str(data))
        self.assertNotIn("Officer2", str(data["review_progress"]))

    def test_approved_waits_for_disbursement_and_has_no_payment_buttons(self):
        loan = self.new_loan()
        services.decide(loan.pk, self.s["officer2"], "approve")
        client = self.page("anna", loan)
        self.assertEqual(client["status"], "approved")
        self.assertTrue(client["awaiting_disbursement"])
        self.assertIsNone(client["review_progress"])
        self.assertEqual(client["installments"], [])  # the payment plan is created at disbursement
        for flag in ("can_pay_online", "can_close_online", "can_close_early", "can_disburse"):
            self.assertFalse(client[flag], flag)
        self.assertIsNone(client["next_payment"])
        # staff: only the loan officer and the admin may disburse
        self.assertTrue(self.page("officer1", loan)["can_disburse"])
        self.assertTrue(self.page("admin", loan)["can_disburse"])
        self.assertFalse(self.page("risk", loan)["can_disburse"])

    def test_big_loan_is_approved_only_after_the_risk_manager(self):
        loan = self.new_loan(1_500_000)
        services.decide(loan.pk, self.s["officer2"], "approve")
        self.assertFalse(self.page("anna", loan)["awaiting_disbursement"])
        services.decide(loan.pk, self.s["risk"], "approve")
        self.assertTrue(self.page("anna", loan)["awaiting_disbursement"])

    def test_rejected_has_no_actions(self):
        loan = self.new_loan()
        services.decide(loan.pk, self.s["officer2"], "reject")
        data = self.page("anna", loan)
        self.assertEqual(data["status"], "rejected")
        self.assertFalse(data["awaiting_disbursement"])
        self.assertIsNone(data["review_progress"])
        self.assertFalse(data["can_pay_online"])

    def test_disbursed_gives_the_client_the_payment_buttons(self):
        loan = self.new_loan()
        services.decide(loan.pk, self.s["officer2"], "approve")
        services.disburse(loan.pk, self.s["officer1"].user)
        data = self.page("anna", loan)
        self.assertEqual(data["status"], "disbursed")
        self.assertFalse(data["awaiting_disbursement"])
        self.assertTrue(data["can_pay_online"])
        self.assertTrue(data["can_close_online"])
        self.assertFalse(data["can_disburse"])

    def test_closed_loan_has_no_actions(self):
        loan = closed_loan(self.s, self.anna, self.product)
        self.assertEqual(loan.status, Loan.Status.CLOSED)
        data = self.page("anna", loan)
        for flag in ("can_pay_online", "can_close_online", "awaiting_disbursement"):
            self.assertFalse(data[flag], flag)
        self.assertIsNone(data["review_progress"])

    def test_client_dashboard_cards_carry_the_same_facts(self):
        applied = self.new_loan()
        approved = self.new_loan()
        services.decide(approved.pk, self.s["officer2"], "approve")
        cards = {c["id"]: c for c in self.as_user("anna").get("/api/dashboard/").json()["my_loans"]}
        self.assertEqual(cards[applied.pk]["review_progress"], {"have": 0, "need": 1})
        self.assertTrue(cards[approved.pk]["awaiting_disbursement"])
        self.assertIsNone(cards[self.loan_a.pk]["review_progress"])
        self.assertFalse(cards[self.loan_a.pk]["awaiting_disbursement"])

    def test_staff_dashboard_lists_approved_loans_waiting_for_disbursement(self):
        loan = self.new_loan()
        services.decide(loan.pk, self.s["officer2"], "approve")
        for user in ("officer1", "admin"):
            data = self.as_user(user).get("/api/dashboard/").json()
            self.assertIn(loan.pk, [row["id"] for row in data["to_disburse"]], user)
            self.assertEqual(data["awaiting_disbursement"], 1, user)
        for user in ("risk", "collector", "anna"):
            data = self.as_user(user).get("/api/dashboard/").json()
            self.assertIsNone(data["to_disburse"], user)
            self.assertIsNone(data["awaiting_disbursement"], user)
