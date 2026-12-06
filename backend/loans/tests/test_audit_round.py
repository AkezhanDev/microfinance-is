"""Bugs found by the audit of 6 December 2026, one test each (see the commit messages for the story)."""
import tempfile
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import Client as DjangoClient

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, transaction

from loans import bank_import, services, trust
from loans.models import Installment, Loan, LoanChange, LoanDecision, Payment, UnmatchedPayment

from .api_base import ApiBase
from .helpers import PASSWORD, ago, closed_loan, make_active_loan, make_client, make_product


def csv_file(text):
    return SimpleUploadedFile("bank.csv", text.encode("utf-8"), content_type="text/csv")


class RestructureKeepsInterestTests(ApiBase):
    def restructure(self, loan, months):
        change = services.request_restructure(loan.pk, self.s["officer1"], months)
        services.decide_restructure(change.pk, self.s["risk"], True)
        loan.refresh_from_db()
        return loan

    def test_nothing_due_yet_the_payoff_does_not_change(self):
        before = services.payoff_quote(self.loan_b)
        loan = self.restructure(self.loan_b, 6)
        after = services.payoff_quote(loan)
        self.assertEqual(after["future_principal_kzt"], before["future_principal_kzt"])
        self.assertEqual(after["saved_interest_kzt"], before["saved_interest_kzt"])  # was 0 before the fix
        self.assertEqual(after["total_kzt"], before["total_kzt"])

    def test_due_interest_becomes_debt_and_future_interest_stays_interest(self):
        today = services.timezone.localdate()
        rows = list(self.loan_a.installments.order_by("number"))
        due_owed = sum(r.amount_due_kzt for r in rows if r.due_date <= today)
        future_principal = sum(r.principal_kzt for r in rows if r.due_date > today)
        future_interest = sum(r.interest_kzt for r in rows if r.due_date > today)
        loan = self.restructure(self.loan_a, 4)
        new = loan.installments.exclude(status=Installment.Status.RESTRUCTURED).filter(paid_kzt=0)
        self.assertEqual(sum(r.principal_kzt for r in new), due_owed + future_principal)
        self.assertEqual(sum(r.interest_kzt for r in new), future_interest)
        self.assertLessEqual(sum(r.principal_kzt for r in loan.installments.all()), loan.amount_kzt + due_owed)

    def test_the_term_is_not_longer_than_the_product_allows(self):
        with self.assertRaises(services.ServiceError):
            services.request_restructure(self.loan_b.pk, self.s["officer1"], self.product.max_term_months + 1)

    def test_tiny_rest_is_split_without_a_negative_part(self):
        parts = services.split_evenly(Decimal("0.04"), 6)
        self.assertEqual((sum(parts), min(parts) >= 0), (Decimal("0.04"), True))

    def test_a_pending_request_is_closed_when_the_loan_is_paid_in_full(self):
        change = services.request_restructure(self.loan_b.pk, self.s["officer1"], 4)
        services.post_payment(self.loan_b.pk, services.remaining_debt(self.loan_b), ago(0), "FULL-1")
        change.refresh_from_db()
        self.assertEqual(change.status, LoanChange.Status.REJECTED)


class PaymentDateTests(ApiBase):
    def test_a_payment_before_the_disbursement_is_refused(self):
        with self.assertRaises(services.ServiceError):
            services.post_payment(self.loan_b.pk, 1000, ago(25), "OLD-1")  # loan_b was disbursed 20 days ago

    def test_an_import_row_dated_before_the_disbursement_goes_to_unmatched(self):
        result = bank_import.import_payments_csv(
            csv_file(f"bank_ref,loan_id,amount_kzt,paid_at\nOLD-2,{self.loan_b.pk},1000,1990-01-01\n"),
            self.s["admin"].user,
        )
        self.assertEqual((result.posted, result.unmatched), (0, 1))

    def test_an_early_close_refuses_a_reference_that_waits_in_unmatched(self):
        UnmatchedPayment.objects.create(bank_ref="WAIT-1", raw_loan_ref="", raw_amount="1", raw_date="", reason="x")
        quote = services.payoff_quote(self.loan_b)
        with self.assertRaises(services.ServiceError):
            services.close_early(self.loan_b.pk, self.s["officer1"], quote["total_kzt"], ago(0), "WAIT-1")


class ImportOrderAndTextTests(ApiBase):
    def test_two_on_time_payments_in_one_file_stay_on_time(self):
        rows = list(self.loan_a.installments.order_by("number")[:2])  # both due dates are in the past
        text = "bank_ref,loan_id,amount_kzt,paid_at\n" + "".join(
            f"ON-{r.number},{self.loan_a.pk},{r.amount_due_kzt},{r.due_date.isoformat()}\n" for r in reversed(rows)
        )
        result = bank_import.import_payments_csv(csv_file(text), self.s["admin"].user)
        self.assertEqual(result.posted, 2)
        flags = list(self.loan_a.installments.filter(number__in=[1, 2]).values_list("was_late", flat=True))
        self.assertEqual(flags, [False, False])

    def test_amounts_with_both_signs_use_the_last_one_as_the_decimal_sign(self):
        cases = {"1.000,50": "1000.50", "45.000,00": "45000.00", "45,000.50": "45000.50", "45,000": "45000.00",
                 "1,5": "1.50", "45 000 tg": "45000.00"}
        for raw, value in cases.items():
            with self.subTest(raw):
                self.assertEqual(bank_import.parse_amount(raw), Decimal(value))
        with self.assertRaises(ValueError):
            bank_import.parse_amount("45.000")  # 45 or 45000? a person decides in Unmatched

    def test_the_result_lines_come_in_the_reader_language(self):
        admin = self.as_user("admin", lang="ru")
        text = "bank_ref,loan_id,amount_kzt,paid_at\nRU-1,999999,1000,%s\n" % ago(1).isoformat()
        body = admin.post("/api/payments/import/", {"file": csv_file(text)}, format="multipart").json()
        self.assertIn("нераспознанные", body["lines"][0]["message"])
        self.assertIn("не найден", body["lines"][0]["message"])

    def test_a_quote_that_is_never_closed_refuses_the_file(self):
        text = 'bank_ref,loan_id,amount_kzt,paid_at\nQ-1,"%s,1000,%s\nQ-2,1,1000,%s\n' % (
            self.loan_b.pk, ago(1).isoformat(), ago(1).isoformat())
        with self.assertRaises(services.ServiceError):
            bank_import.import_payments_csv(csv_file(text), self.s["admin"].user)


class OverdueByDateTests(ApiBase):
    def test_the_score_sees_an_overdue_installment_without_a_nightly_job(self):
        # Anna's loan: disbursed 70 days ago, nothing paid, the saved status was never refreshed
        self.assertFalse(Installment.objects.filter(loan=self.loan_a, status=Installment.Status.LATE).exists())
        score, notes = services.score_application(self.anna, 100_000, 6, Decimal("24"))
        self.assertIn("late|2|20", notes)

    def test_an_amount_too_small_for_the_term_is_refused(self):
        tiny = make_product(name="Tiny", rate="0", lo=1, hi=10, tmax=60)
        with self.assertRaises(services.ServiceError):
            services.create_loan(self.boris, self.s["officer1"], tiny, 1, 60)


class TrustCleanLoanTests(ApiBase):
    def test_a_loan_closed_on_the_day_it_was_disbursed_does_not_count(self):
        client = make_client("Fast Closer")
        loan = make_active_loan(self.s, client, self.product, 100_000, 1)
        quote = services.payoff_quote(loan)
        services.close_early(loan.pk, self.s["officer1"], quote["total_kzt"], ago(0), "FAST-1")
        summary = trust.trust_summary(client)
        self.assertEqual((summary["clean_loans"], summary["level"]), (0, 0))

    def test_a_loan_paid_by_its_schedule_counts(self):
        client = make_client("Steady Payer")
        closed_loan(self.s, client, self.product)
        self.assertEqual(trust.trust_summary(client)["clean_loans"], 1)


class DatabaseRulesOfTheAuditTests(ApiBase):
    """Migration 0009: the same rules hold when the services are skipped."""

    def refused(self, make, text):
        with self.assertRaises(DatabaseError) as caught, transaction.atomic():
            make()
        self.assertIn(text, str(caught.exception))

    def test_a_payment_before_the_disbursement(self):
        self.refused(lambda: Payment.objects.create(loan=self.loan_b, amount_kzt=1000, paid_at=ago(30), bank_ref="DB-1"),
                     "before the loan was disbursed")

    def test_a_loan_with_a_reject_decision_cannot_be_approved(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        LoanDecision.objects.create(loan=loan, employee=self.s["officer2"], decision="approve")
        LoanDecision.objects.create(loan=loan, employee=self.s["risk"], decision="reject")
        self.refused(lambda: Loan.objects.filter(pk=loan.pk).update(status="approved"), "rejected loan")

    def test_rejected_needs_a_reject_decision(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        self.refused(lambda: Loan.objects.filter(pk=loan.pk).update(status="rejected"), "reject decision")

    def test_a_loan_with_debt_cannot_be_closed(self):
        self.refused(lambda: Loan.objects.filter(pk=self.loan_a.pk).update(status="closed"), "unpaid installments")

    def test_a_new_loan_cannot_start_as_disbursed(self):
        self.refused(lambda: Loan.objects.create(
            client=self.boris, officer=self.s["officer1"], product=self.product, amount_kzt=99_999_999,
            term_months=999, rate_percent=24, status="disbursed", disbursed_at=ago(1)), "starts as applied")


class AdminAndAccessTests(ApiBase):
    def test_the_api_does_not_delete_a_client_login(self):
        client_user = self.anna.user
        self.assert_error(self.as_user("admin").delete(f"/api/users/{client_user.pk}/"), 403)
        self.assertTrue(get_user_model().objects.filter(pk=client_user.pk).exists())

    def test_the_django_admin_does_not_let_the_admin_delete_itself(self):
        admin_user = self.s["admin"].user
        site = DjangoClient()
        site.force_login(admin_user)
        response = site.post(f"/admin/auth/user/{admin_user.pk}/delete/", {"post": "yes"})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(get_user_model().objects.filter(pk=admin_user.pk).exists())

    def test_a_stranger_cannot_lock_out_a_real_user(self):
        stranger = self.as_user()
        for _ in range(6):
            stranger.post("/api/auth/login/", {"username": "officer1", "password": "wrong"}, REMOTE_ADDR="10.0.0.9")
        me = self.as_user()
        ok = me.post("/api/auth/login/", {"username": "officer1", "password": PASSWORD}, REMOTE_ADDR="10.0.0.1")
        self.assertEqual(ok.status_code, 200, ok.content[:200])


class SearchAndListsTests(ApiBase):
    def setUp(self):
        super().setUp()
        services.post_payment(self.loan_a.pk, 1000, ago(1), "SRCH-1")

    def test_search_finds_payments_by_the_client_name(self):
        body = self.as_user("officer1").get("/api/search/?q=Anna").json()
        self.assertEqual([p["bank_ref"] for p in body["payments"]], ["SRCH-1"])

    def test_a_loan_number_with_a_hash_sign_is_found(self):
        body = self.as_user("officer1").get(f"/api/search/?q=%23{self.loan_a.pk}").json()
        self.assertIn(self.loan_a.pk, [loan["id"] for loan in body["loans"]])

    def test_the_collector_cannot_search_payments_by_name(self):
        body = self.as_user("collector").get("/api/payments/?q=Anna").json()
        self.assertEqual(body["count"], 0)

    def test_the_late_list_csv_follows_the_days_filter(self):
        text = self.as_user("collector").get("/api/collections/export.csv?min_days=9999").content.decode()
        self.assertEqual(len(text.strip().splitlines()), 1)  # only the header


class RestoreGuardTests(ApiBase):
    def test_an_empty_backup_does_not_wipe_the_data(self):
        with tempfile.TemporaryDirectory() as folder:
            empty = Path(folder) / "empty.json"
            empty.write_text("[]", encoding="utf-8")
            with self.assertRaises(CommandError):
                call_command("restore", str(empty), yes=True, verbosity=0)
        self.assertTrue(Loan.objects.filter(pk=self.loan_a.pk).exists())


class ReviewFollowUpTests(ApiBase):
    def test_staff_find_a_payment_by_the_client_name_on_the_payments_page(self):
        services.post_payment(self.loan_a.pk, 1000, ago(1), "NAME-1")
        body = self.as_user("officer1").get("/api/payments/?q=Anna").json()
        self.assertEqual([p["bank_ref"] for p in body["results"]], ["NAME-1"])

    def test_the_same_reference_in_other_letters_is_a_duplicate_in_the_import(self):
        services.post_payment(self.loan_a.pk, 1000, ago(1), "CASE-1")
        result = bank_import.import_payments_csv(
            csv_file(f"bank_ref,loan_id,amount_kzt,paid_at\ncase-1,{self.loan_a.pk},1000,{ago(1).isoformat()}\n"),
            self.s["admin"].user)
        self.assertEqual((result.duplicates, result.posted), (1, 0))

    def test_many_wrong_passwords_from_many_addresses_still_lock_the_account(self):
        for n in range(50):
            self.as_user().post("/api/auth/login/", {"username": "officer1", "password": "wrong"}, REMOTE_ADDR=f"10.1.{n}.1")
        r = self.as_user().post("/api/auth/login/", {"username": "officer1", "password": PASSWORD}, REMOTE_ADDR="10.2.0.1")
        self.assertEqual(r.status_code, 429)

    def test_a_few_cents_of_interest_join_the_principal(self):
        self.assertEqual(sum(services.split_evenly(Decimal("0.12"), 12)), Decimal("0.12"))
