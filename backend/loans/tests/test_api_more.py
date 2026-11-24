"""Import, unmatched list, search, CSV, reports, backup, audit and languages."""
import json

from django.core.files.uploadedfile import SimpleUploadedFile

from loans import bank_import, services
from loans.models import AuditLog, UnmatchedPayment

from .api_base import ApiBase
from .helpers import ago


def csv_file(text, name="b.csv"):
    return SimpleUploadedFile(name, text.encode())


class ImportApiTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.c = self.as_user("collector")

    def upload(self, text):
        return self.c.post("/api/payments/import/", {"file": csv_file(text)}, format="multipart").json()

    def test_import_counters_and_idempotent_second_run(self):
        text = (f"bank_ref,loan_id,amount_kzt,paid_at\nG-1,{self.loan_a.pk},10000,{ago(1)}\n"
                f"G-2,{self.loan_a.pk},45 000 tg,{ago(1)}\n")
        first = self.upload(text)
        self.assertEqual((first["posted"], first["duplicates"]), (2, 0))
        self.assertEqual(first["lines"][0]["outcome"], "posted")
        second = self.upload(text)
        self.assertEqual((second["posted"], second["duplicates"]), (0, 2))

    def test_problem_rows_go_to_unmatched_and_can_be_resolved_or_dismissed(self):
        text = ("bank_ref,loan_id,amount_kzt,paid_at\n"
                f"B-1,999,15000,{ago(1)}\nB-2,,15000,{ago(1)}\n"
                f"B-3,{self.loan_a.pk},abc,{ago(1)}\nB-4,{self.loan_a.pk},15000,2030-01-01\n")
        result = self.upload(text)
        self.assertEqual(result["unmatched"], 4)
        open_rows = self.c.get("/api/payments/unmatched/").json()["results"]
        self.assertEqual(len(open_rows), 4)
        ids = {r["bank_ref"]: r["id"] for r in open_rows}
        ok = self.c.post(f"/api/payments/unmatched/{ids['B-1']}/resolve/", {"loan_id": self.loan_a.pk}, format="json")
        self.assertEqual(ok.status_code, 200)
        bad = self.c.post(f"/api/payments/unmatched/{ids['B-3']}/resolve/", {"loan_id": self.loan_a.pk}, format="json")
        self.assert_error(bad, 400, "rule_broken")
        future = self.c.post(f"/api/payments/unmatched/{ids['B-4']}/resolve/", {"loan_id": self.loan_a.pk}, format="json")
        self.assertIn("future", future.json()["detail"])
        self.assertEqual(self.c.post(f"/api/payments/unmatched/{ids['B-3']}/dismiss/", {"note": "text"}, format="json").status_code, 200)
        self.assertEqual(len(self.c.get("/api/payments/unmatched/").json()["results"]), 2)
        self.assertEqual(len(self.c.get("/api/payments/unmatched/?show=all").json()["results"]), 4)
        self.assertEqual(UnmatchedPayment.objects.get(bank_ref="B-3").note, "text")

    def test_resolve_needs_a_loan_number(self):
        bank_import.import_payments_csv(csv_file("bank_ref,loan_id,amount_kzt,paid_at\nX,999,1,2026-01-01\n"), None)
        item = UnmatchedPayment.objects.get()
        r = self.c.post(f"/api/payments/unmatched/{item.pk}/resolve/", {}, format="json")
        self.assertIn("loan_id", self.assert_error(r, 400, "validation_error")["fields"])

    def test_unmatched_reason_is_translated(self):
        self.upload("bank_ref,loan_id,amount_kzt,paid_at\nR-1,999,100,2026-01-01\n")
        ru = self.as_user("collector", "ru").get("/api/payments/unmatched/").json()["results"][0]["reason"]
        self.assertEqual(ru, "Кредит не найден")

    def test_broken_file_gives_a_rule_error(self):
        r = self.c.post("/api/payments/import/", {"file": csv_file("a,b\n1,2\n")}, format="multipart")
        self.assert_error(r, 400, "rule_broken")


class SearchReportsTests(ApiBase):
    def test_search_finds_three_kinds_of_records(self):
        services.post_payment(self.loan_a.pk, 1000, ago(1), "FIND-ME-1")
        c = self.as_user("officer1")
        self.assertEqual(c.get("/api/search/?q=Anna").json()["clients"][0]["full_name"], "Anna Client")
        self.assertEqual(c.get(f"/api/search/?q={self.loan_a.pk}").json()["loans"][0]["id"], self.loan_a.pk)
        self.assertEqual(c.get("/api/search/?q=FIND-ME").json()["payments"][0]["bank_ref"], "FIND-ME-1")
        self.assertEqual(len(c.get(f"/api/search/?q={self.anna.iin}").json()["clients"]), 1)
        self.assertEqual(c.get("/api/search/").json()["clients"], [])

    def test_search_does_not_break_on_strange_input(self):
        c = self.as_user("officer1")
        for q in ["' OR 1=1 --", "<script>alert(1)</script>", "%", "💥", "9" * 40]:
            self.assertEqual(c.get("/api/search/", {"q": q}).status_code, 200, q)

    def test_client_list_masks_the_iin_and_detail_shows_it(self):
        c = self.as_user("officer1")
        row = c.get("/api/clients/?q=Anna").json()["results"][0]
        self.assertTrue(row["masked_iin"].startswith("********"))
        self.assertNotIn("iin", row)
        detail = c.get(f"/api/clients/{self.anna.pk}/").json()
        self.assertEqual(detail["iin"], self.anna.iin)
        self.assertEqual(detail["loans"][0]["id"], self.loan_a.pk)

    def test_late_clients_csv(self):
        r = self.as_user("collector").get("/api/collections/export.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r["Content-Disposition"])
        body = r.content.decode()
        self.assertIn("loan_id,full_name,phone,overdue_amount_kzt,days_past_due", body)
        self.assertIn("Anna Client", body)
        self.assertNotIn("Boris Client", body)  # Boris is not late
        self.assertTrue(AuditLog.objects.filter(action="collections.export").exists())

    def test_collections_min_days_filter(self):
        c = self.as_user("risk")
        self.assertEqual(len(c.get("/api/collections/").json()["results"]), 1)
        self.assertEqual(len(c.get("/api/collections/?min_days=999").json()["results"]), 0)

    def test_report_numbers(self):
        data = self.as_user("risk").get("/api/reports/").json()
        self.assertEqual(data["summary"]["active_loans"], 2)
        self.assertIn("par30_percent", data["summary"])
        self.assertEqual({r["status"] for r in data["by_status"]}, {"disbursed"})
        self.assertEqual(data["by_officer"][0]["officer"], "Officer1")

    def test_dashboard_blocks_per_role(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        risk = self.as_user("risk").get("/api/dashboard/").json()
        self.assertEqual(risk["waiting"][0]["id"], loan.pk)
        self.assertIsNotNone(risk["summary"])
        self.assertIsNone(risk["unmatched_open"])
        self.assertEqual(self.as_user("officer1").get("/api/dashboard/").json()["waiting"], [])
        collector = self.as_user("collector").get("/api/dashboard/").json()
        self.assertIsNone(collector["summary"])
        self.assertEqual(collector["unmatched_open"], 0)
        admin = self.as_user("admin").get("/api/dashboard/").json()
        self.assertTrue(admin["audit_rows"])


class BackupApiTests(ApiBase):
    def test_backup_is_post_only_and_admin_only(self):
        url = "/api/backup/download/"
        self.assertEqual(self.as_user("admin").get(url).status_code, 405)
        self.assert_error(self.as_user("officer1").post(url), 403)
        self.assert_error(self.as_user("collector").post(url), 403)

    def test_backup_contains_all_data(self):
        r = self.as_user("admin").post("/api/backup/download/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r["Content-Disposition"])
        data = json.loads(r.content)
        models = {row["model"] for row in data}
        for name in ("loans.client", "loans.loan", "loans.loandecision", "loans.installment", "auth.user", "loans.employee"):
            self.assertIn(name, models)
        self.assertEqual(sum(1 for row in data if row["model"] == "loans.loan"), 2)
        self.assertNotIn("loans.loanbalance", models)  # a view is calculated, not saved
        self.assertTrue(AuditLog.objects.filter(action="backup.download").exists())

    def test_backup_info_and_audit_log(self):
        admin = self.as_user("admin")
        admin.post("/api/backup/download/")
        self.assertEqual(admin.get("/api/backup/").json()["audit_rows"][0]["action"], "backup.download")
        audit = admin.get("/api/audit/").json()
        self.assertEqual(set(audit), {"count", "page", "pages", "results"})
        self.assertEqual(audit["results"][0]["user"], "admin")


class LanguageTests(ApiBase):
    def test_error_text_follows_accept_language(self):
        payload = {"client": self.anna.pk, "product": self.product.pk, "amount_kzt": "40000", "term_months": 6}
        texts = {}
        for lang in ("en", "ru", "kk"):
            r = self.as_user("officer1", lang).post("/api/loans/", payload, format="json")
            texts[lang] = self.assert_error(r, 400, "rule_broken")["detail"]
        self.assertTrue(texts["en"].startswith("Amount for this product"))
        self.assertTrue(texts["ru"].startswith("Сумма"), texts["ru"])
        self.assertNotEqual(texts["kk"], texts["en"])
        self.assertNotEqual(texts["kk"], texts["ru"])

    def test_forbidden_text_in_three_languages(self):
        seen = set()
        for lang in ("en", "ru", "kk"):
            seen.add(self.as_user("collector", lang).get("/api/clients/").json()["detail"])
        self.assertEqual(len(seen), 3)

    def test_field_error_in_russian_and_kazakh(self):
        for lang, word in (("ru", "ИИН"), ("kk", "ЖСН")):
            r = self.as_user("officer1", lang).post("/api/clients/", {"iin": "1"}, format="json")
            self.assertIn(word, r.json()["fields"]["iin"], lang)

    def test_score_lines_are_translated(self):
        data = self.as_user("officer1", "ru").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertTrue(any("дохода" in line for line in data["score_lines"]), data["score_lines"])

    def test_me_reports_the_language(self):
        for lang in ("en", "ru", "kk"):
            self.assertEqual(self.as_user("officer1", lang).get("/api/auth/me/").json()["language"], lang)

    def test_old_language_cookie_is_ignored(self):
        c = self.as_user("officer1", "ru")
        c.cookies["django_language"] = "kk"
        self.assertEqual(c.get("/api/auth/me/").json()["language"], "ru")

    def test_not_logged_in_text(self):
        self.assertEqual(self.as_user(None, "ru").get("/api/auth/me/").json()["detail"], "Войдите в систему.")
