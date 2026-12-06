"""The loan story through the API: create, approve, disburse, import, restructure."""
from django.core.files.uploadedfile import SimpleUploadedFile

from loans import services
from loans.models import AuditLog, Client, Loan, LoanChange, LoanDecision

from .api_base import ApiBase
from .helpers import ago


class LoginTests(ApiBase):
    def test_login_me_logout(self):
        c = self.as_user()
        self.assert_error(c.get("/api/auth/me/"), 403, "not_authenticated")
        self.assert_error(c.post("/api/auth/login/", {"username": "officer1", "password": "bad"}, format="json"),
                          400, "bad_credentials")
        r = c.post("/api/auth/login/", {"username": "officer1", "password": "Test12345!"}, format="json")
        self.assertEqual(r.status_code, 200)
        me = c.get("/api/auth/me/").json()
        self.assertEqual(me["role"], "loan_officer")
        self.assertEqual(me["language"], "en")
        self.assertIn("clients", me["menu"])
        self.assertNotIn("backup", me["menu"])
        self.assertEqual(c.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(c.get("/api/auth/me/").status_code, 403)

    def test_menu_of_every_role(self):
        menus = {u: self.as_user(u).get("/api/auth/me/").json()["menu"]
                 for u in ("officer1", "risk", "collector", "admin", "anna")}
        self.assertEqual(menus["anna"], ["dashboard", "trust"])
        self.assertEqual(menus["collector"], ["dashboard", "payments", "import", "unmatched", "collections"])
        self.assertNotIn("clients", menus["collector"])
        self.assertIn("reports", menus["risk"])
        self.assertNotIn("reports", menus["officer1"])
        self.assertTrue({"backup", "audit", "users", "products"} <= set(menus["admin"]))

    def test_user_without_a_role_cannot_log_in(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_user("nobody", password="Test12345!")
        r = self.as_user().post("/api/auth/login/", {"username": "nobody", "password": "Test12345!"}, format="json")
        self.assert_error(r, 400, "bad_credentials")


class WorkflowTests(ApiBase):
    def test_full_flow_through_the_api(self):
        o1, o2, collector = self.as_user("officer1"), self.as_user("officer2"), self.as_user("collector")
        # 1. officer creates a client and a loan
        r = o1.post("/api/clients/", {"iin": "123456789012", "full_name": "New Person", "phone": "+77012223344",
                                      "city": "Almaty", "monthly_income_kzt": "900000"}, format="json")
        self.assertEqual(r.status_code, 201)
        new_client = Client.objects.get(iin="123456789012")
        r = o1.post("/api/loans/", {"client": new_client.pk, "product": self.product.pk,
                                    "amount_kzt": "400000", "term_months": 6}, format="json")
        self.assertEqual(r.status_code, 201)
        loan = Loan.objects.get(client=new_client)
        detail = r.json()
        self.assertEqual(detail["id"], loan.pk)
        self.assertTrue(detail["score_lines"])
        # 2. the creator cannot approve it (flag + server refuses)
        self.assertTrue(detail["creator_blocked"])
        self.assertFalse(detail["can_decide"])
        self.assert_error(o1.post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json"), 400, "rule_broken")
        loan.refresh_from_db()
        self.assertEqual(loan.status, Loan.Status.APPLIED)
        # 3. another officer approves
        r = o2.post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve", "comment": "ok"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "approved")
        self.assertEqual(r.json()["decisions"][0]["comment"], "ok")
        # 4. disburse -> payment plan
        r = o1.post(f"/api/loans/{loan.pk}/disburse/")
        self.assertEqual(r.json()["status"], "disbursed")
        self.assertEqual(len(r.json()["installments"]), 6)
        # 5. collector imports a bank file
        csv = f"bank_ref,loan_id,amount_kzt,paid_at\nW-1,{loan.pk},1000,{ago(0).isoformat()}\n"
        r = collector.post("/api/payments/import/", {"file": SimpleUploadedFile("b.csv", csv.encode())}, format="multipart")
        self.assertEqual(r.json()["posted"], 1)
        self.assertEqual(loan.payments.count(), 1)
        # 6. audit log has the story
        actions = set(AuditLog.objects.values_list("action", flat=True))
        self.assertTrue({"loan.create", "loan.approve", "loan.disburse", "payment.post", "payments.import"} <= actions)

    def test_big_loan_needs_two_approvals_one_from_risk(self):
        rich = self.as_user("officer1").post("/api/clients/", {
            "iin": "111111111111", "full_name": "Rich", "phone": "+77010000001", "city": "A",
            "monthly_income_kzt": "9000000"}, format="json").json()
        r = self.as_user("officer1").post("/api/loans/", {"client": rich["id"], "product": self.product.pk,
                                                         "amount_kzt": "1500000", "term_months": 12}, format="json")
        loan_id = r.json()["id"]
        r = self.as_user("officer2").post(f"/api/loans/{loan_id}/decide/", {"decision": "approve"}, format="json")
        data = r.json()
        self.assertEqual(data["status"], "applied")
        self.assertEqual((data["approval"]["have"], data["approval"]["need"]), (1, 2))
        self.assertTrue(data["approval"]["missing_risk"])
        r = self.as_user("risk").post(f"/api/loans/{loan_id}/decide/", {"decision": "approve"}, format="json")
        self.assertEqual(r.json()["status"], "approved")

    def test_decide_flags_for_officer2_and_risk(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        self.assertTrue(self.as_user("officer2").get(f"/api/loans/{loan.pk}/").json()["can_decide"])
        self.assertTrue(self.as_user("risk").get(f"/api/loans/{loan.pk}/").json()["can_decide"])
        self.assertFalse(self.as_user("admin").get(f"/api/loans/{loan.pk}/").json()["can_decide"])
        self.as_user("officer2").post(f"/api/loans/{loan.pk}/decide/", {"decision": "reject"}, format="json")
        self.assertFalse(self.as_user("officer2").get(f"/api/loans/{loan.pk}/").json()["can_decide"])

    def test_bad_decision_value_is_a_validation_error(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        r = self.as_user("officer2").post(f"/api/loans/{loan.pk}/decide/", {"decision": "maybe"}, format="json")
        body = self.assert_error(r, 400, "validation_error")
        self.assertIn("decision", body["fields"])

    def test_client_cannot_post_a_decision(self):
        loan = services.create_loan(self.boris, self.s["officer1"], self.product, 100_000, 3)
        r = self.as_user("anna").post(f"/api/loans/{loan.pk}/decide/", {"decision": "approve"}, format="json")
        self.assert_error(r, 403)
        self.assertEqual(LoanDecision.objects.filter(loan=loan).count(), 0)

    def test_restructure_through_the_api(self):
        r = self.as_user("officer1").post(f"/api/loans/{self.loan_a.pk}/restructure/",
                                          {"new_term_months": 8, "comment": "x"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["pending_change"])
        self.assertFalse(r.json()["can_ask_restructure"])
        change = LoanChange.objects.get()
        self.assertTrue(self.as_user("risk").get(f"/api/loans/{self.loan_a.pk}/").json()["can_decide_change"])
        self.assert_error(self.as_user("officer2").post(f"/api/restructure/{change.pk}/decide/",
                                                        {"decision": "approve"}, format="json"), 403)
        r = self.as_user("risk").post(f"/api/restructure/{change.pk}/decide/", {"decision": "approve"}, format="json")
        data = r.json()
        self.assertEqual(data["id"], self.loan_a.pk)  # same loan number
        statuses = [i["status"] for i in data["installments"]]
        self.assertEqual(statuses.count("pending"), 8)
        self.assertIn("restructured", statuses)
        self.assertEqual(data["changes"][0]["status"], "approved")

    def test_forms_give_field_errors_in_one_shape(self):
        o1 = self.as_user("officer1")
        r = o1.post("/api/clients/", {"iin": "123", "full_name": "", "phone": "x", "city": "",
                                      "monthly_income_kzt": "-5"}, format="json")
        body = self.assert_error(r, 400, "validation_error")
        self.assertEqual(body["fields"]["iin"], "IIN must have exactly 12 digits.")
        self.assertEqual(set(body["fields"]), {"iin", "full_name", "phone", "city", "monthly_income_kzt"})
        r = o1.post("/api/loans/", {"client": self.anna.pk, "product": self.product.pk,
                                    "amount_kzt": "0", "term_months": 6}, format="json")
        self.assertIn("amount_kzt", self.assert_error(r, 400, "validation_error")["fields"])

    def test_product_limits_are_a_rule_error_not_a_field_error(self):
        r = self.as_user("officer1").post("/api/loans/", {"client": self.anna.pk, "product": self.product.pk,
                                                         "amount_kzt": "40000", "term_months": 6}, format="json")
        body = self.assert_error(r, 400, "rule_broken")
        self.assertIn("50 000 to 5 000 000", body["detail"])  # spaces, like the pages

    def test_non_csv_upload_is_refused(self):
        r = self.as_user("collector").post("/api/payments/import/", {"file": SimpleUploadedFile("evil.exe", b"MZ")},
                                           format="multipart")
        body = self.assert_error(r, 400, "validation_error")
        self.assertEqual(body["fields"]["file"], "Please upload a .csv file.")

    def test_unknown_loan_gives_404(self):
        self.assert_error(self.as_user("officer1").get("/api/loans/99999/"), 404, "not_found")

    def test_money_is_text_not_float(self):
        data = self.as_user("officer1").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertIsInstance(data["amount_kzt"], str)
        self.assertIsInstance(data["balance"]["balance"], str)
        self.assertIsInstance(data["installments"][0]["amount_due_kzt"], str)

    def test_loan_list_filters_and_page_shape(self):
        c = self.as_user("officer1")
        data = c.get("/api/loans/").json()
        self.assertEqual(set(data), {"count", "page", "pages", "results"})
        self.assertEqual(data["count"], 2)
        data = c.get("/api/loans/?status=applied").json()
        self.assertEqual(data["count"], 0)
        self.assertEqual(c.get(f"/api/loans/?q={self.loan_a.pk}").json()["count"], 1)
        self.assertEqual(c.get("/api/loans/?q=Boris").json()["results"][0]["client_name"], "Boris Client")

    def test_page_size_is_15(self):
        for n in range(20):
            from .helpers import make_client

            make_client(f"Person {n:02d}")
        data = self.as_user("officer1").get("/api/clients/").json()
        self.assertEqual((data["count"], data["pages"], len(data["results"])), (22, 2, 15))
        self.assertEqual(len(self.as_user("officer1").get("/api/clients/?page=2").json()["results"]), 7)
        self.assertEqual(self.as_user("officer1").get("/api/clients/?page=99").json()["page"], 2)
