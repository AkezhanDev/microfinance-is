"""Prompt 8: odd inputs never give a stack trace, a double click is safe, and lists do not grow in queries (no N+1)."""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext

from loans.models import Payment, UnmatchedPayment

from .api_base import ApiBase
from .helpers import ago, make_active_loan, make_client, make_product

HEAD = "bank_ref,loan_id,amount_kzt,paid_at\n"


class CsvEdgeTests(ApiBase):
    """Every odd file: HTTP 200 with a result, or the standard 400 body. Never a 500 and never a traceback."""

    def post(self, raw, name="bank.csv"):
        c = self.as_user("collector")
        return c.post("/api/payments/import/", {"file": SimpleUploadedFile(name, raw, content_type="text/csv")}, format="multipart")

    def row(self, ref="E-1", loan=None, amount="1000", day=None):
        return f"{ref},{loan or self.loan_a.pk},{amount},{day or ago(2).isoformat()}\n"

    def assert_plain(self, response):
        self.assertLess(response.status_code, 500, response.content[:300])
        body = response.content.decode("utf-8", "replace")
        for bad in ("Traceback", "File \"/", "psycopg", "django.db", "Exception"):
            self.assertNotIn(bad, body)

    def test_good_variants_are_read(self):
        cases = {
            "bom": ("﻿" + HEAD + self.row("B-1")).encode("utf-8"),
            "crlf": (HEAD + self.row("B-2")).replace("\n", "\r\n").encode(),
            "blank lines": (HEAD + "\n\n" + self.row("B-3") + "\n\n").encode(),
            "semicolon": (HEAD.replace(",", ";") + self.row("B-4").replace(",", ";")).encode(),
            "bom + semicolon + crlf": ("﻿" + HEAD.replace(",", ";") + self.row("B-5").replace(",", ";")).replace("\n", "\r\n").encode("utf-8"),
            "spaces around values": (HEAD + f" B-6 , {self.loan_a.pk} , 1000 , {ago(2).isoformat()} \n").encode(),
        }
        for name, raw in cases.items():
            with self.subTest(name):
                response = self.post(raw)
                self.assertEqual(response.status_code, 200, response.content[:200])
                self.assertEqual(response.json()["posted"], 1, response.json())

    def test_odd_values_become_invalid_or_unmatched_rows_not_errors(self):
        odd = {
            "negative": "-5000", "zero": "0", "huge": "9" * 30, "exponent": "1e30",
            "words": "ten thousand", "unicode digits": "١٢٣٤", "only spaces": "   ", "nan": "NaN", "infinity": "Infinity",
        }
        for name, amount in odd.items():
            with self.subTest(name):
                response = self.post((HEAD + self.row(f"O-{name[:6]}", amount=amount)).encode())
                self.assert_plain(response)
                self.assertEqual(response.status_code, 200, response.content[:200])
                data = response.json()
                self.assertEqual(data["posted"], 0, data)
        self.assertEqual(Payment.objects.filter(bank_ref__startswith="O-").count(), 0)

    def test_many_decimals_are_rounded_to_cents(self):
        """Decision (see docs/KNOWN_ISSUES.md): 1000.123456789 is read as 1000.12, like the rest of the money in the system."""
        data = self.post((HEAD + self.row("DEC-1", amount="1000.123456789")).encode()).json()
        self.assertEqual(data["posted"], 1, data)
        self.assertEqual(str(Payment.objects.get(bank_ref="DEC-1").amount_kzt), "1000.12")

    def test_odd_references_and_text(self):
        refs = ["", "   ", "Ж-ΩΩ-😀", "x" * 61, "a,b", '"quoted"', "=SUM(A1)"]
        for ref in refs:
            with self.subTest(repr(ref)[:20]):
                response = self.post((HEAD + f'"{ref}",{self.loan_a.pk},1000,{ago(2).isoformat()}\n').encode())
                self.assert_plain(response)
                self.assertEqual(response.status_code, 200, response.content[:200])

    def test_bad_files_get_the_standard_error(self):
        cases = {
            "empty": b"",
            "header only": HEAD.encode(),
            "wrong columns": b"a,b,c\n1,2,3\n",
            "wrong encoding": (HEAD + "Ж-1,1,1000,2026-01-01\n").encode("cp1251"),
            "binary": bytes(range(256)) * 40,
            "nul byte": b"bank_ref,loan_id\x00,amount_kzt,paid_at\n",
        }
        for name, raw in cases.items():
            with self.subTest(name):
                response = self.post(raw)
                self.assert_plain(response)
                if response.status_code != 200:
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(set(response.json()), {"detail", "code", "fields"})

    def test_a_file_over_the_limit_is_refused_politely(self):
        big = (HEAD + self.row("BIG-1")).encode() + b"#" * (5 * 1024 * 1024)
        response = self.post(big)
        self.assert_plain(response)
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json()["detail"])

    def test_the_same_file_twice_posts_once(self):
        raw = (HEAD + self.row("TWICE-1")).encode()
        first, second = self.post(raw).json(), self.post(raw).json()
        self.assertEqual((first["posted"], second["posted"], second["duplicates"]), (1, 0, 1))
        self.assertEqual(Payment.objects.filter(bank_ref="TWICE-1").count(), 1)

    def test_the_same_bank_ref_twice_in_one_file(self):
        data = self.post((HEAD + self.row("DUP-1") + self.row("DUP-1")).encode()).json()
        self.assertEqual((data["posted"], data["duplicates"]), (1, 1))


class DoubleSubmitTests(ApiBase):
    """Pressing a button twice must not do the action twice."""

    def test_apply_twice_posts_once(self):
        c = self.as_user("collector")
        row = UnmatchedPayment.objects.create(bank_ref="AP-1", amount_kzt=1000, paid_at=ago(2), reason="no loan")
        url = f"/api/payments/unmatched/{row.pk}/resolve/"
        first = c.post(url, {"loan_id": self.loan_a.pk}, format="json")
        second = c.post(url, {"loan_id": self.loan_a.pk}, format="json")
        self.assertEqual(first.status_code, 200, first.content[:200])
        self.assertEqual(second.status_code, 400, second.content[:200])
        self.assertEqual(Payment.objects.filter(bank_ref="AP-1").count(), 1)

    def test_approving_twice_gives_a_plain_message_and_one_decision(self):
        from loans import services

        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        officer2 = self.as_user("officer2")
        first = officer2.post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json")
        second = self.as_user("officer2").post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json")
        self.assertEqual(first.status_code, 200, first.content[:200])
        self.assertEqual(second.status_code, 400, second.content[:200])
        self.assertEqual(set(second.json()), {"detail", "code", "fields"})
        self.assertEqual(loan.decisions.count(), 1)

    def test_a_second_officer_deciding_after_the_first_gets_a_plain_message(self):
        from loans import services

        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 6)
        self.as_user("officer2").post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json")
        late = self.as_user("risk").post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json")
        self.assertLess(late.status_code, 500)
        if late.status_code != 200:
            self.assertEqual(set(late.json()), {"detail", "code", "fields"})
        self.assertEqual(loan.decisions.count(), 1)


class QueryCountTests(ApiBase):
    """The number of queries of a list must not grow with the number of rows (no N+1)."""

    def queries(self, user, url):
        c = self.as_user(user)
        with CaptureQueriesContext(connection) as ctx:
            response = c.get(url)
        self.assertEqual(response.status_code, 200, (url, response.content[:200]))
        return len(ctx)

    def grow(self, n=4):
        product = make_product("Extra", fee="1")
        for i in range(n):
            client = make_client(f"Grow Client {i}", income=5_000_000)
            make_active_loan(self.s, client, product, 100_000 + i, 6, disbursed=ago(90))
            UnmatchedPayment.objects.create(bank_ref=f"GR-{i}", amount_kzt=1000 + i, paid_at=ago(1), reason="no loan", raw_loan_ref="999")

    def test_lists_do_not_grow_in_queries(self):
        urls = [
            ("officer1", "/api/loans/"), ("officer1", "/api/clients/"), ("officer1", "/api/payments/"),
            ("collector", "/api/payments/unmatched/"), ("collector", "/api/collections/"),
            ("admin", "/api/audit/"), ("admin", "/api/users/"), ("officer1", "/api/search/?q=Grow"),
            ("risk", "/api/reports/"), ("officer1", "/api/dashboard/"), ("admin", "/api/ai-runs/"),
        ]
        UnmatchedPayment.objects.create(bank_ref="GR-BASE", amount_kzt=1, paid_at=ago(1), reason="no loan")  # a list with 1 row is the base
        before = {url: self.queries(user, url) for user, url in urls}
        self.grow()
        for user, url in urls:
            with self.subTest(url):
                self.assertLessEqual(self.queries(user, url), before[url], f"{url} asks the database more often with more rows")


class BackupInfoTests(ApiBase):
    def test_the_backup_page_knows_the_time_of_the_last_download(self):
        admin = self.as_user("admin")
        self.assertIsNone(admin.get("/api/backup/").json()["last_backup"])
        self.assertEqual(admin.post("/api/backup/download/").status_code, 200)
        last = admin.get("/api/backup/").json()["last_backup"]
        self.assertEqual((last["action"], last["user"]), ("backup.download", "admin"))
        self.assertTrue(last["created_at"])
