"""The Admin role: full CRUD for users (with roles), products and clients through the API."""
from django.contrib.auth import get_user_model

from loans.models import AuditLog, Client, Employee, LoanProduct, Role

from .api_base import ApiBase
from .helpers import PASSWORD, make_client

NEW_PASSWORD = PASSWORD + "-new"  # passes the password policy; built from the test password, not written out

NEW_USER = {"username": "newrisk", "full_name": "New Risk", "role": Role.RISK_MANAGER, "password": "Str0ng-Pass-77"}


class UserCrudTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.admin = self.as_user("admin")

    def test_admin_creates_a_user_with_a_role_and_that_user_can_work(self):
        r = self.admin.post("/api/users/", NEW_USER, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["role"], Role.RISK_MANAGER)
        employee = Employee.objects.get(user__username="newrisk")
        self.assertFalse(employee.user.is_superuser)  # only the Admin role gets the admin site
        c = self.as_user()
        self.assertEqual(c.post("/api/auth/login/", {"username": "newrisk", "password": "Str0ng-Pass-77"},
                                format="json").status_code, 200)
        self.assertEqual(c.get("/api/reports/").status_code, 200)
        self.assertEqual(c.get("/api/backup/").status_code, 403)

    def test_user_list_has_roles_and_clients(self):
        rows = {u["username"]: u for u in self.admin.get("/api/users/").json()}
        self.assertEqual(rows["officer1"]["role"], Role.LOAN_OFFICER)
        self.assertEqual(rows["anna"]["role"], Role.CLIENT)

    def test_role_can_be_changed(self):
        pk = get_user_model().objects.get(username="officer2").pk
        r = self.admin.patch(f"/api/users/{pk}/", {"role": Role.COLLECTOR}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["role"], Role.COLLECTOR)
        self.assertEqual(self.as_user("officer2").get("/api/clients/").status_code, 403)
        self.assertTrue(AuditLog.objects.filter(action="user.update").exists())

    def test_admin_role_gets_and_loses_admin_site_rights(self):
        self.admin.post("/api/users/", {**NEW_USER, "username": "boss", "role": Role.ADMIN}, format="json")
        user = get_user_model().objects.get(username="boss")
        self.assertTrue(user.is_staff and user.is_superuser)
        self.admin.patch(f"/api/users/{user.pk}/", {"role": Role.COLLECTOR}, format="json")
        user.refresh_from_db()
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_password_change_and_lock(self):
        pk = get_user_model().objects.get(username="collector").pk
        self.admin.patch(f"/api/users/{pk}/", {"password": NEW_PASSWORD, "is_active": False}, format="json")
        self.assertFalse(self.as_user().login(username="collector", password=NEW_PASSWORD))
        self.admin.patch(f"/api/users/{pk}/", {"is_active": True}, format="json")
        self.assertTrue(self.as_user().login(username="collector", password=NEW_PASSWORD))

    def test_validation_errors(self):
        r = self.admin.post("/api/users/", {"username": "officer1", "full_name": "x", "role": "wizard",
                                            "password": "123"}, format="json")
        fields = self.assert_error(r, 400, "validation_error")["fields"]
        self.assertEqual(set(fields), {"username", "role", "password"})
        r = self.admin.post("/api/users/", {"username": "n1", "full_name": "x", "role": Role.ADMIN}, format="json")
        self.assertIn("password", self.assert_error(r, 400)["fields"])

    def test_admin_cannot_remove_own_access(self):
        me = get_user_model().objects.get(username="admin").pk
        self.assert_error(self.admin.delete(f"/api/users/{me}/"), 403)
        self.assert_error(self.admin.patch(f"/api/users/{me}/", {"role": Role.COLLECTOR}, format="json"), 403)

    def test_delete_user_without_loans_works_and_with_loans_shows_the_database_text(self):
        self.admin.post("/api/users/", NEW_USER, format="json")
        pk = get_user_model().objects.get(username="newrisk").pk
        self.assertEqual(self.admin.delete(f"/api/users/{pk}/").status_code, 204)
        officer = get_user_model().objects.get(username="officer1").pk  # created loans (PROTECT)
        body = self.assert_error(self.admin.delete(f"/api/users/{officer}/"), 400, "protected")
        self.assertIn("cannot be deleted", body["detail"])  # our own sentence, not the text of Django
        self.assertTrue(get_user_model().objects.filter(pk=officer).exists())

    def test_client_users_are_not_edited_here(self):
        pk = get_user_model().objects.get(username="anna").pk
        self.assert_error(self.admin.patch(f"/api/users/{pk}/", {"full_name": "X"}, format="json"), 403)


class ProductCrudTests(ApiBase):
    BODY = {"name": "Mini", "rate_percent": "18.5", "min_amount_kzt": "10000", "max_amount_kzt": "90000",
            "min_term_months": 1, "max_term_months": 6, "is_active": True}

    def test_product_crud(self):
        admin = self.as_user("admin")
        r = admin.post("/api/products/", self.BODY, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        pk = r.json()["id"]
        self.assertEqual(r.json()["rate_percent"], "18.50")
        r = admin.patch(f"/api/products/{pk}/", {"max_amount_kzt": "95000", "is_active": False}, format="json")
        self.assertEqual(r.json()["max_amount_kzt"], "95000.00")
        names = [p["name"] for p in admin.get("/api/products/").json()]
        self.assertIn("Mini", names)
        self.assertNotIn("Mini", [p["name"] for p in admin.get("/api/products/?active=1").json()])
        self.assertEqual(admin.delete(f"/api/products/{pk}/").status_code, 204)

    def test_officer_can_read_products_but_not_change_them(self):
        officer = self.as_user("officer1")
        self.assertEqual(officer.get("/api/products/").status_code, 200)
        self.assert_error(officer.post("/api/products/", self.BODY, format="json"), 403)

    def test_range_checks_have_clear_texts(self):
        admin = self.as_user("admin")
        r = admin.post("/api/products/", {**self.BODY, "min_amount_kzt": "100000"}, format="json")
        self.assertIn("min_amount_kzt", self.assert_error(r, 400, "validation_error")["fields"])
        r = admin.post("/api/products/", {**self.BODY, "min_term_months": 9}, format="json")
        self.assertIn("min_term_months", self.assert_error(r, 400)["fields"])
        r = admin.post("/api/products/", {**self.BODY, "name": "Standard"}, format="json")
        self.assertIn("name", self.assert_error(r, 400)["fields"])

    def test_product_used_by_loans_cannot_be_deleted(self):
        r = self.as_user("admin").delete(f"/api/products/{self.product.pk}/")
        self.assert_error(r, 400, "protected")
        self.assertTrue(LoanProduct.objects.filter(pk=self.product.pk).exists())

    def test_limit_change_is_used_by_new_applications(self):
        admin = self.as_user("admin")
        admin.patch(f"/api/products/{self.product.pk}/", {"max_amount_kzt": "1000000"}, format="json")
        r = self.as_user("officer1").post("/api/loans/", {"client": self.anna.pk, "product": self.product.pk,
                                                         "amount_kzt": "4000000", "term_months": 12}, format="json")
        self.assert_error(r, 400, "rule_broken")

    def test_inactive_product_is_refused_for_new_loans(self):
        self.as_user("admin").patch(f"/api/products/{self.product.pk}/", {"is_active": False}, format="json")
        r = self.as_user("officer1").post("/api/loans/", {"client": self.anna.pk, "product": self.product.pk,
                                                         "amount_kzt": "100000", "term_months": 6}, format="json")
        self.assertIn("product", self.assert_error(r, 400, "validation_error")["fields"])


class ClientCrudTests(ApiBase):
    def test_admin_edits_a_client(self):
        lonely = make_client("Lonely")
        r = self.as_user("admin").patch(f"/api/clients/{lonely.pk}/", {"city": "Astana", "monthly_income_kzt": "777"},
                                        format="json")
        self.assertEqual(r.status_code, 200, r.content)
        lonely.refresh_from_db()
        self.assertEqual((lonely.city, int(lonely.monthly_income_kzt)), ("Astana", 777))
        r = self.as_user("admin").patch(f"/api/clients/{lonely.pk}/", {"iin": "12"}, format="json")
        self.assertEqual(self.assert_error(r, 400)["fields"]["iin"], "IIN must have exactly 12 digits.")

    def test_duplicate_iin_is_a_field_error(self):
        r = self.as_user("officer1").post("/api/clients/", {"iin": self.anna.iin, "full_name": "Copy", "phone": "+77010000000",
                                                           "city": "A", "monthly_income_kzt": "1"}, format="json")
        self.assertIn("iin", self.assert_error(r, 400, "validation_error")["fields"])

    def test_client_without_loans_is_deleted_client_with_loans_is_protected(self):
        lonely = make_client("Lonely")
        admin = self.as_user("admin")
        self.assertEqual(admin.delete(f"/api/clients/{lonely.pk}/").status_code, 204)
        self.assertFalse(Client.objects.filter(pk=lonely.pk).exists())
        body = self.assert_error(admin.delete(f"/api/clients/{self.anna.pk}/"), 400, "protected")
        self.assertIn("cannot be deleted", body["detail"])  # our own sentence, not the text of Django
        self.assertTrue(Client.objects.filter(pk=self.anna.pk).exists())

    def test_officer_cannot_edit_or_delete_clients(self):
        officer = self.as_user("officer1")
        self.assert_error(officer.patch(f"/api/clients/{self.anna.pk}/", {"city": "X"}, format="json"), 403)
        self.assert_error(officer.delete(f"/api/clients/{self.anna.pk}/"), 403)

    def test_client_options_for_the_loan_form(self):
        rows = self.as_user("officer1").get("/api/clients/options/").json()
        self.assertEqual({r["full_name"] for r in rows}, {"Anna Client", "Boris Client"})
