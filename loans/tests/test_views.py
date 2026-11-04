import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import translation

from loans import services
from loans.models import AuditLog, Loan, LoanChange, LoanDecision, Role

from .helpers import PASSWORD, ago, make_active_loan, make_client, make_employee, make_product, make_staff


class ViewBase(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.product = make_product()
        self.anna = make_client("Anna Client", income=5_000_000)
        self.boris = make_client("Boris Client", income=5_000_000)
        self.anna.user = make_employee("anna_login", Role.LOAN_OFFICER).user  # replaced below
        self.anna.user = None
        from django.contrib.auth import get_user_model
        self.anna_user = get_user_model().objects.create_user("anna", password=PASSWORD)
        self.anna.user = self.anna_user
        self.anna.save()
        self.loan_a = make_active_loan(self.s, self.anna, self.product, 300_000, 6, disbursed=ago(70))
        self.loan_b = make_active_loan(self.s, self.boris, self.product, 200_000, 6, disbursed=ago(20))

    def login(self, username):
        c = self.client
        c.logout()
        self.assertTrue(c.login(username=username, password=PASSWORD))
        return c


class AccessTests(ViewBase):
    def test_anonymous_goes_to_login(self):
        for name in ("dashboard", "client_list", "loan_list", "payment_list", "reports", "backup_page"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("/login/", r["Location"])

    def test_role_matrix(self):
        matrix = {
            # page: roles that may open it
            "client_list": {"officer1", "risk", "admin"},
            "loan_list": {"officer1", "risk", "admin"},
            "search": {"officer1", "risk", "admin"},
            "payment_list": {"officer1", "risk", "admin", "collector"},
            "payment_import": {"collector", "admin"},
            "unmatched_list": {"collector", "admin"},
            "collections": {"officer1", "risk", "admin", "collector"},
            "reports": {"risk", "admin"},
            "backup_page": {"admin"},
            "audit_log": {"admin"},
        }
        users = ["officer1", "risk", "admin", "collector", "anna"]
        for page, allowed in matrix.items():
            for user in users:
                code = self.login(user).get(reverse(page)).status_code
                self.assertEqual(code, 200 if user in allowed else 403, f"{user} -> {page}")

    def test_collector_cannot_see_client_or_loan_details(self):
        c = self.login("collector")
        self.assertEqual(c.get(reverse("client_detail", args=[self.anna.pk])).status_code, 403)
        self.assertEqual(c.get(reverse("loan_detail", args=[self.loan_a.pk])).status_code, 403)

    def test_collector_page_shows_name_phone_and_amount_but_no_iin(self):
        r = self.login("collector").get(reverse("collections"))
        self.assertContains(r, "Anna Client")
        self.assertContains(r, "+77010000000")
        self.assertNotContains(r, self.anna.iin[-4:] + "<")

    def test_client_sees_only_own_loans(self):
        c = self.login("anna")
        self.assertEqual(c.get(reverse("loan_detail", args=[self.loan_a.pk])).status_code, 200)
        self.assertEqual(c.get(reverse("loan_detail", args=[self.loan_b.pk])).status_code, 403)
        r = c.get(reverse("dashboard"))
        self.assertContains(r, f"#{self.loan_a.pk}")
        self.assertNotContains(r, f"#{self.loan_b.pk}")

    def test_client_does_not_see_score_or_decisions(self):
        r = self.login("anna").get(reverse("loan_detail", args=[self.loan_a.pk]))
        self.assertNotContains(r, "Score")
        self.assertNotContains(r, "Approval")

    def test_django_admin_only_for_admin_role(self):
        self.assertEqual(self.login("admin").get("/admin/").status_code, 200)
        for user in ("officer1", "risk", "collector"):
            self.assertEqual(self.login(user).get("/admin/").status_code, 302, user)

    def test_admin_site_cannot_edit_decisions_or_payments(self):
        c = self.login("admin")
        for model in ("loandecision", "payment", "installment"):
            r = c.get(f"/admin/loans/{model}/add/")
            self.assertEqual(r.status_code, 403, model)


class WorkflowTests(ViewBase):
    def test_full_flow_through_the_web_pages(self):
        # 1. officer creates a client and a loan
        c = self.login("officer1")
        r = c.post(reverse("client_create"), {
            "iin": "123456789012", "full_name": "New Person", "phone": "+77012223344",
            "city": "Almaty", "monthly_income_kzt": "900000"})
        self.assertEqual(r.status_code, 302)
        from loans.models import Client
        new_client = Client.objects.get(iin="123456789012")
        r = c.post(reverse("loan_create"), {
            "client": new_client.pk, "product": self.product.pk, "amount_kzt": "400000", "term_months": "6"})
        loan = Loan.objects.filter(client=new_client).get()
        self.assertRedirects(r, reverse("loan_detail", args=[loan.pk]))
        # 2. the creator cannot approve it (no buttons + server refuses)
        page = c.get(reverse("loan_detail", args=[loan.pk]))
        self.assertContains(page, "maker-checker")
        c.post(reverse("loan_decide", args=[loan.pk]), {"decision": "approve"})
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPLIED)
        # 3. another officer approves
        c = self.login("officer2")
        c.post(reverse("loan_decide", args=[loan.pk]), {"decision": "approve", "comment": "ok"})
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPROVED)
        # 4. disburse -> payment plan
        c.post(reverse("loan_disburse", args=[loan.pk]))
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.DISBURSED)
        self.assertEqual(loan.installments.count(), 6)
        # 5. collector imports a bank file
        c = self.login("collector")
        first = loan.installments.get(number=1)
        csv = f"bank_ref,loan_id,amount_kzt,paid_at\nW-1,{loan.pk},1000,{ago(0).isoformat()}\n"
        r = c.post(reverse("payment_import"), {"file": SimpleUploadedFile("b.csv", csv.encode())})
        self.assertContains(r, "W-1")
        self.assertEqual(loan.payments.count(), 1)
        # 6. audit log has the story
        actions = set(AuditLog.objects.values_list("action", flat=True))
        self.assertTrue({"loan.create", "loan.approve", "loan.disburse", "payment.post", "payments.import"} <= actions)

    def test_decide_requires_post(self):
        c = self.login("officer2")
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        self.assertEqual(c.get(reverse("loan_decide", args=[loan.pk])).status_code, 405)

    def test_client_cannot_post_a_decision(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        r = self.login("anna").post(reverse("loan_decide", args=[loan.pk]), {"decision": "approve"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(LoanDecision.objects.filter(loan=loan).count(), 0)

    def test_restructure_through_the_pages(self):
        c = self.login("officer1")
        c.post(reverse("restructure_request", args=[self.loan_a.pk]), {"new_term_months": "8", "comment": "x"})
        change = LoanChange.objects.get()
        self.assertEqual(self.login("officer2").post(reverse("restructure_decide", args=[change.pk]), {"decision": "approve"}).status_code, 403)
        self.login("risk").post(reverse("restructure_decide", args=[change.pk]), {"decision": "approve"})
        change.refresh_from_db()
        self.assertEqual(change.status, "approved")

    def test_forms_show_errors_instead_of_crashing(self):
        c = self.login("officer1")
        r = c.post(reverse("client_create"), {"iin": "123", "full_name": "", "phone": "x", "city": "", "monthly_income_kzt": "-5"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "IIN must have exactly 12 digits")
        r = c.post(reverse("loan_create"), {"client": self.anna.pk, "product": self.product.pk, "amount_kzt": "5", "term_months": "6"})
        self.assertEqual(r.status_code, 200)

    def test_non_csv_upload_is_refused(self):
        c = self.login("collector")
        r = c.post(reverse("payment_import"), {"file": SimpleUploadedFile("evil.exe", b"MZ")})
        self.assertContains(r, "Please upload a .csv file")

    def test_unknown_page_gives_404_page(self):
        r = self.login("officer1").get(reverse("loan_detail", args=[99999]))
        self.assertEqual(r.status_code, 404)


class SearchAndExportTests(ViewBase):
    def test_search_finds_three_kinds_of_records(self):
        services.post_payment(self.loan_a.pk, 1000, ago(1), "FIND-ME-1")
        c = self.login("officer1")
        self.assertContains(c.get(reverse("search"), {"q": "Anna"}), "Anna Client")
        self.assertContains(c.get(reverse("search"), {"q": str(self.loan_a.pk)}), f"#{self.loan_a.pk}")
        self.assertContains(c.get(reverse("search"), {"q": "FIND-ME"}), "FIND-ME-1")
        self.assertContains(c.get(reverse("search"), {"q": self.anna.iin[:6]}), "Anna Client")

    def test_search_does_not_break_on_strange_input(self):
        c = self.login("officer1")
        for q in ["' OR 1=1 --", "<script>alert(1)</script>", "%", "💥", "9" * 40]:
            r = c.get(reverse("search"), {"q": q})
            self.assertEqual(r.status_code, 200, q)
            self.assertNotContains(r, "<script>alert(1)</script>")

    def test_late_clients_csv(self):
        r = self.login("collector").get(reverse("collections_csv"))
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertIn("loan_id,full_name,phone,overdue_amount_kzt,days_past_due", body)
        self.assertIn("Anna Client", body)
        self.assertNotIn("Boris Client", body)  # Boris is not late

    def test_report_numbers(self):
        r = self.login("risk").get(reverse("reports"))
        self.assertContains(r, "PAR30")


class BackupTests(ViewBase):
    def test_backup_is_post_only_and_admin_only(self):
        url = reverse("backup_download")
        self.assertEqual(self.login("admin").get(url).status_code, 405)
        self.assertEqual(self.login("officer1").post(url).status_code, 403)
        self.assertEqual(self.login("collector").post(url).status_code, 403)

    def test_backup_contains_all_data(self):
        r = self.login("admin").post(reverse("backup_download"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r["Content-Disposition"])
        data = json.loads(r.content)
        models = {row["model"] for row in data}
        for name in ("loans.client", "loans.loan", "loans.loandecision", "loans.installment", "auth.user", "loans.employee"):
            self.assertIn(name, models)
        self.assertEqual(sum(1 for row in data if row["model"] == "loans.loan"), 2)
        self.assertNotIn("loans.loanbalance", models)  # a view is calculated, not saved
        self.assertTrue(AuditLog.objects.filter(action="backup.download").exists())


class BackupCommandTests(TransactionTestCase):
    """TRUNCATE inside restore needs a real transaction, so this is not a normal TestCase."""

    def test_backup_and_restore_commands(self):
        import tempfile
        from pathlib import Path
        from django.core.management import call_command

        staff = make_staff()
        client = make_client(income=5_000_000)
        loan = make_active_loan(staff, client, make_product(), 300_000, 6, disbursed=ago(40))
        services.post_payment(loan.pk, 5000, ago(1), "BK-1")
        with tempfile.TemporaryDirectory() as folder:
            call_command("backup", dir=folder, verbosity=0)
            file = next(Path(folder).glob("*.json"))
            # Break the data, then restore it.
            from django.db import connection
            with connection.cursor() as cur:
                cur.execute("TRUNCATE payments, installments, loan_decisions, loans CASCADE")
            self.assertEqual(Loan.objects.count(), 0)
            call_command("restore", str(file), yes=True, verbosity=0)
            restored = Loan.objects.get(pk=loan.pk)
            self.assertEqual(restored.installments.count(), 6)
            self.assertEqual(restored.payments.get().bank_ref, "BK-1")
            self.assertEqual(restored.decisions.count(), 1)


class LanguageTests(ViewBase):
    def test_login_page_in_three_languages(self):
        for code, word in (("en", "Log in"), ("ru", "Войти"), ("kk", "Кіру")):
            r = self.client.get(reverse("login"), HTTP_ACCEPT_LANGUAGE=code)
            self.assertContains(r, word, msg_prefix=code)

    def test_language_switch_is_remembered(self):
        c = self.login("officer1")
        c.post(reverse("set_language"), {"language": "ru", "next": "/"})
        r = c.get(reverse("dashboard"))
        self.assertContains(r, "Главная")
        c.post(reverse("set_language"), {"language": "kk", "next": "/"})
        self.assertContains(c.get(reverse("dashboard")), "Басты бет")

    def test_every_page_works_in_every_language(self):
        c = self.login("admin")
        for lang in ("en", "ru", "kk"):
            c.post(reverse("set_language"), {"language": lang, "next": "/"})
            for name in ("dashboard", "client_list", "loan_list", "payment_list", "unmatched_list", "collections", "reports", "backup_page", "audit_log", "search"):
                self.assertEqual(c.get(reverse(name)).status_code, 200, f"{lang} {name}")
            self.assertEqual(c.get(reverse("loan_detail", args=[self.loan_a.pk])).status_code, 200)
