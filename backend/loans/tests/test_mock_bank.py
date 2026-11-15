"""Demo bank: payment intents, ownership, expiry, cancel, locks in the database."""
from datetime import timedelta
from decimal import Decimal

from django.db import DatabaseError, IntegrityError, transaction
from django.utils import timezone

from loans import mock_bank, services
from loans.models import AuditLog, Payment, PaymentIntent

from .api_base import ApiBase
from .helpers import ago


class NextPaymentTests(ApiBase):
    def test_overdue_plus_the_next_installment(self):
        rows = list(self.loan_a.installments.order_by("number"))  # 70 days ago: #1 and #2 are overdue
        quote = mock_bank.next_payment(self.loan_a)
        self.assertEqual(quote["overdue_kzt"], rows[0].amount_due_kzt + rows[1].amount_due_kzt)
        self.assertEqual(quote["next"]["number"], 3)
        self.assertEqual(quote["total_kzt"], quote["overdue_kzt"] + rows[2].amount_due_kzt)

    def test_nothing_overdue_means_only_the_next_one(self):
        quote = mock_bank.next_payment(self.loan_b)  # 20 days ago: #1 is due in 10 days
        self.assertEqual((quote["overdue_kzt"], quote["next"]["number"]), (Decimal("0"), 1))

    def test_a_part_payment_lowers_the_amount(self):
        before = mock_bank.next_payment(self.loan_b)["total_kzt"]
        services.post_payment(self.loan_b.pk, Decimal("1000"), ago(0), "PART-1")
        self.assertEqual(mock_bank.next_payment(self.loan_b)["total_kzt"], before - 1000)

    def test_only_overdue_left(self):
        loan = self.loan_a
        for inst in loan.installments.filter(number__gte=3):
            inst.paid_kzt = inst.amount_due_kzt
            inst.save()
        quote = mock_bank.next_payment(loan)
        self.assertIsNone(quote["next"])
        self.assertEqual(quote["total_kzt"], quote["overdue_kzt"])


class IntentTests(ApiBase):
    def ask(self, user="anna", loan=None, kind="installment"):
        loan = loan or self.loan_a
        return self.as_user(user).post(f"/api/loans/{loan.pk}/pay-intent/", {"kind": kind}, format="json")

    def test_one_open_request_per_loan_and_kind(self):
        first = self.ask().json()
        self.assertEqual(self.ask().json()["code"], first["code"])  # the same one
        other = self.ask(kind="early_close").json()
        self.assertNotEqual(other["code"], first["code"])  # another kind is another request
        self.assertEqual(PaymentIntent.objects.filter(loan=self.loan_a).count(), 2)

    def test_an_expired_request_is_replaced(self):
        first = self.ask().json()
        PaymentIntent.objects.filter(code=first["code"]).update(expires_at=timezone.now() - timedelta(minutes=1))
        new = self.ask().json()
        self.assertNotEqual(new["code"], first["code"])
        self.assertEqual(PaymentIntent.objects.get(code=first["code"]).status, "expired")

    def test_the_database_allows_only_one_pending_request_per_loan_and_kind(self):
        self.ask()
        with self.assertRaises(IntegrityError), transaction.atomic():
            PaymentIntent.objects.create(
                loan=self.loan_a, kind="installment", amount_kzt=Decimal("5"), code="MB-DUPLICATE00",
                expires_at=timezone.now() + timedelta(minutes=5),
            )

    def test_only_an_active_loan_and_only_the_owner(self):
        self.assert_error(self.ask(loan=self.loan_b), 403)  # Boris's loan
        applied = services.create_loan(self.anna, self.s["officer1"], self.product, 100_000, 6)
        self.assert_error(self.ask(loan=applied), 400, "rule_broken")
        gift = self.as_user("anna").post(f"/api/loans/{self.loan_a.pk}/pay-intent/", {"kind": "gift"}, format="json")
        self.assert_error(gift, 400, "validation_error")

    def test_early_close_is_refused_with_a_pending_restructuring(self):
        services.request_restructure(self.loan_a.pk, self.s["officer1"], 3)
        self.assert_error(self.ask(kind="early_close"), 400, "rule_broken")
        self.assertEqual(self.ask(kind="installment").status_code, 200)  # a normal payment is still fine

    def test_another_client_cannot_see_confirm_or_cancel(self):
        code = self.ask().json()["code"]
        from django.contrib.auth import get_user_model
        from .helpers import PASSWORD
        self.boris.user = get_user_model().objects.create_user("boris", password=PASSWORD)
        self.boris.save()
        boris = self.as_user("boris")
        for r in (boris.get(f"/api/mock-bank/{code}/"), boris.post(f"/api/mock-bank/{code}/confirm/"),
                  boris.post(f"/api/mock-bank/{code}/cancel/")):
            self.assert_error(r, 403)
        self.assertEqual(PaymentIntent.objects.get(code=code).status, "pending")

    def test_unknown_code_is_404(self):
        self.assert_error(self.as_user("anna").get("/api/mock-bank/MB-NOPE/"), 404)

    def test_get_shows_the_request(self):
        code = self.ask().json()["code"]
        d = self.as_user("anna").get(f"/api/mock-bank/{code}/").json()
        self.assertEqual((d["status"], d["kind"], d["loan"]["id"]), ("pending", "installment", self.loan_a.pk))
        self.assertEqual(d["loan"]["client_name"], "Anna Client")

    def test_a_time_out_expires_the_request_at_confirm(self):
        code = self.ask().json()["code"]
        PaymentIntent.objects.filter(code=code).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.as_user("anna").get(f"/api/mock-bank/{code}/").json()["status"], "expired")
        d = self.as_user("anna").post(f"/api/mock-bank/{code}/confirm/").json()
        self.assertEqual(d["result"], "expired")
        self.assertIn("expired", d["reason"])
        self.assertFalse(Payment.objects.filter(bank_ref=code).exists())

    def test_cancel(self):
        anna = self.as_user("anna")
        code = self.ask().json()["code"]
        self.assertEqual(anna.post(f"/api/mock-bank/{code}/cancel/").json()["status"], "cancelled")
        self.assertEqual(anna.post(f"/api/mock-bank/{code}/cancel/").json()["status"], "cancelled")  # again: same
        self.assert_error(anna.post(f"/api/mock-bank/{code}/confirm/"), 400, "rule_broken")
        self.assertEqual(self.ask().json()["status"], "pending")  # a new request is possible
        self.assertNotEqual(self.ask().json()["code"], code)

    def test_a_paid_request_cannot_be_cancelled(self):
        anna = self.as_user("anna")
        code = self.ask().json()["code"]
        anna.post(f"/api/mock-bank/{code}/confirm/")
        self.assert_error(anna.post(f"/api/mock-bank/{code}/cancel/"), 400, "rule_broken")

    def test_confirm_pays_and_writes_the_audit(self):
        anna = self.as_user("anna")
        code = self.ask().json()["code"]
        d = anna.post(f"/api/mock-bank/{code}/confirm/").json()
        self.assertEqual((d["result"], d["status"], d["reason"]), ("paid", "paid", ""))
        payment = Payment.objects.get(bank_ref=code)  # the code is the bank reference
        self.assertEqual(payment.posted_by.username, "anna")
        intent = PaymentIntent.objects.get(code=code)
        self.assertEqual(intent.payment_id, payment.pk)
        self.assertTrue(AuditLog.objects.filter(action="payment.mock_bank", object_id=str(intent.pk)).exists())

    def test_a_paid_request_is_locked_in_the_database(self):
        code = self.ask().json()["code"]
        self.as_user("anna").post(f"/api/mock-bank/{code}/confirm/")
        intent = PaymentIntent.objects.get(code=code)
        with self.assertRaises(DatabaseError), transaction.atomic():
            PaymentIntent.objects.filter(pk=intent.pk).update(amount_kzt=Decimal("1"))
        with self.assertRaises(DatabaseError), transaction.atomic():
            PaymentIntent.objects.filter(pk=intent.pk).update(status="pending")
        with self.assertRaises(DatabaseError), transaction.atomic():
            PaymentIntent.objects.filter(pk=intent.pk).delete()
        # a request that is not paid can still change
        other = self.ask(kind="early_close").json()["code"]
        PaymentIntent.objects.filter(code=other).update(status="cancelled")

    def test_deleting_the_user_keeps_the_paid_request(self):
        code = self.ask().json()["code"]
        self.as_user("anna").post(f"/api/mock-bank/{code}/confirm/")
        self.anna.user.delete()  # the link to the user is removed, the row stays
        self.assertIsNone(PaymentIntent.objects.get(code=code).created_by)

    def test_check_rules_in_the_database(self):
        base = dict(loan=self.loan_a, expires_at=timezone.now(), code="MB-CHECKRULE01")
        for bad in (dict(kind="installment", amount_kzt=Decimal("0")),
                    dict(kind="gift", amount_kzt=Decimal("5")),
                    dict(kind="installment", amount_kzt=Decimal("5"), status="paid"),  # paid without a payment
                    dict(kind="installment", amount_kzt=Decimal("5"), status="done")):
            with self.assertRaises(IntegrityError), transaction.atomic():
                PaymentIntent.objects.create(**base, **bad)


class ClientPagesTests(ApiBase):
    def test_client_loan_page_has_the_portal_fields(self):
        d = self.as_user("anna").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertEqual(d["next_payment"]["next"]["number"], 3)
        self.assertEqual(Decimal(d["next_payment"]["total_kzt"]), mock_bank.next_payment(self.loan_a)["total_kzt"])
        self.assertTrue(d["can_pay_online"] and d["can_close_online"])
        self.assertIn("paid_percent", d["balance"])
        officer = self.as_user("officer1").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertFalse(officer["can_pay_online"] or officer["can_close_online"])

    def test_dashboard_cards(self):
        cards = self.as_user("anna").get("/api/dashboard/").json()["my_loans"]
        self.assertEqual([c["id"] for c in cards], [self.loan_a.pk])
        card = cards[0]
        self.assertEqual(card["status"], "disbursed")
        self.assertGreater(Decimal(card["overdue_amount"]), 0)
        self.assertEqual(card["next_payment"]["next"]["number"], 3)
        self.assertEqual(card["paid_percent"], 0)
        self.assertNotIn("score", card)

    def test_closed_loan_card(self):
        from .helpers import closed_loan
        loan = closed_loan(self.s, self.anna, self.product)
        card = next(c for c in self.as_user("anna").get("/api/dashboard/").json()["my_loans"] if c["id"] == loan.pk)
        self.assertEqual((card["paid_percent"], card["next_payment"], card["overdue_amount"]), (100, None, None))

    def test_a_fresh_loan_page_next_payment_is_none_when_closed(self):
        from .helpers import closed_loan
        loan = closed_loan(self.s, self.anna, self.product)
        d = self.as_user("anna").get(f"/api/loans/{loan.pk}/").json()
        self.assertEqual((d["next_payment"], d["payoff"], d["can_pay_online"], d["can_close_online"]), (None, None, False, False))
