"""Who may call which endpoint. Every endpoint x every role -> expected status."""
from django.urls import get_resolver

from .api_base import ApiBase

USERS = ["anon", "officer1", "risk", "collector", "admin", "anna"]
STAFF = {"officer1", "risk", "admin"}
EVERYONE = STAFF | {"collector", "anna"}
BANK = {"collector", "admin"}
ADMIN = {"admin"}
CLIENT = {"anna"}

# (method, route as written in urls.py, url to call, roles that pass the role check)
# For allowed roles the request may still fail with 400 or 404 (empty body, unknown id): never 403.
MATRIX = [
    ("GET", "auth/me/", "auth/me/", EVERYONE),
    ("POST", "auth/change-password/", "auth/change-password/", EVERYONE),
    ("GET", "dashboard/", "dashboard/", EVERYONE),
    ("GET", "clients/", "clients/", STAFF),
    ("POST", "clients/", "clients/", {"officer1", "admin"}),
    ("GET", "clients/options/", "clients/options/", STAFF),
    ("GET", "clients/<int:pk>/", "clients/{anna}/", STAFF),
    ("GET", "clients/<int:pk>/trust/", "clients/{anna}/trust/", STAFF),
    ("GET", "my/trust/", "my/trust/", CLIENT),
    ("PATCH", "clients/<int:pk>/", "clients/999999/", ADMIN),
    ("DELETE", "clients/<int:pk>/", "clients/999999/", ADMIN),
    ("GET", "loans/", "loans/", STAFF),
    ("POST", "loans/", "loans/", {"officer1"}),
    ("GET", "loans/<int:pk>/", "loans/{loan_a}/", EVERYONE - {"collector"}),
    ("GET", "loans/<int:pk>/ai-review/", "loans/999999/ai-review/", STAFF),
    ("POST", "assistant/chat/", "assistant/chat/", STAFF | CLIENT),
    ("POST", "loans/<int:pk>/decide/", "loans/999999/decide/", {"officer1", "risk"}),
    ("POST", "loans/<int:pk>/disburse/", "loans/999999/disburse/", {"officer1", "admin"}),
    ("POST", "loans/<int:pk>/restructure/", "loans/999999/restructure/", {"officer1"}),
    ("POST", "loans/<int:pk>/close-early/", "loans/999999/close-early/", {"officer1"}),
    ("POST", "loans/<int:pk>/pay-intent/", "loans/999999/pay-intent/", CLIENT),
    ("GET", "mock-bank/<str:code>/", "mock-bank/MB-NONE/", CLIENT),
    ("POST", "mock-bank/<str:code>/confirm/", "mock-bank/MB-NONE/confirm/", CLIENT),
    ("POST", "mock-bank/<str:code>/cancel/", "mock-bank/MB-NONE/cancel/", CLIENT),
    ("POST", "restructure/<int:pk>/decide/", "restructure/999999/decide/", {"risk"}),
    ("GET", "payments/", "payments/", STAFF | {"collector"}),
    ("POST", "payments/import/", "payments/import/", BANK),
    ("GET", "payments/unmatched/", "payments/unmatched/", BANK),
    ("POST", "payments/unmatched/<int:pk>/resolve/", "payments/unmatched/999999/resolve/", BANK),
    ("POST", "payments/unmatched/<int:pk>/dismiss/", "payments/unmatched/999999/dismiss/", BANK),
    ("GET", "payments/unmatched/<int:pk>/ai-suggest/", "payments/unmatched/999999/ai-suggest/", BANK),
    ("POST", "payments/unmatched/<int:pk>/ai-suggest/", "payments/unmatched/999999/ai-suggest/", BANK),
    ("POST", "payments/unmatched/ai-suggest-batch/", "payments/unmatched/ai-suggest-batch/", BANK),
    ("GET", "payments/unmatched/ai-summary/", "payments/unmatched/ai-summary/", BANK),
    ("GET", "ai-runs/", "ai-runs/", ADMIN),
    ("GET", "collections/", "collections/", STAFF | {"collector"}),
    ("GET", "collections/export.csv", "collections/export.csv", STAFF | {"collector"}),
    ("GET", "search/", "search/?q=Anna", STAFF),
    ("GET", "reports/", "reports/", {"risk", "admin"}),
    ("GET", "backup/", "backup/", ADMIN),
    ("POST", "backup/download/", "backup/download/", ADMIN),
    ("GET", "audit/", "audit/", ADMIN),
    ("GET", "products/", "products/", STAFF),
    ("POST", "products/", "products/", ADMIN),
    ("PATCH", "products/<int:pk>/", "products/999999/", ADMIN),
    ("DELETE", "products/<int:pk>/", "products/999999/", ADMIN),
    ("GET", "users/", "users/", ADMIN),
    ("POST", "users/", "users/", ADMIN),
    ("PATCH", "users/<int:pk>/", "users/999999/", ADMIN),
    ("DELETE", "users/<int:pk>/", "users/999999/", ADMIN),
]
# These routes need no role: login page helpers and the Swagger docs.
OPEN_ROUTES = {"auth/csrf/", "auth/login/", "auth/logout/", "schema/", "docs/"}


class RoleMatrixTests(ApiBase):
    def test_every_route_is_in_the_matrix(self):
        """A new endpoint needs a row in MATRIX. This test fails until you add it."""
        api = next(p for p in get_resolver().url_patterns if str(p.pattern) == "api/")
        routes = {str(p.pattern) for p in api.url_patterns}
        covered = {row[1] for row in MATRIX} | OPEN_ROUTES
        self.assertEqual(routes - covered, set(), "add these routes to MATRIX")

    def test_role_matrix(self):
        ids = {"anna": self.anna.pk, "loan_a": self.loan_a.pk}
        for method, _route, url, allowed in MATRIX:
            for user in USERS:
                client = self.as_user(None if user == "anon" else user)
                response = client.generic(method, "/api/" + url.format(**ids))
                where = f"{user} {method} {url}"
                if user in allowed:
                    self.assertIn(response.status_code, (200, 201, 204, 400, 404), where)
                elif user == "anon":
                    self.assertEqual(response.status_code, 403, where)
                    self.assertEqual(response.json()["code"], "not_authenticated", where)
                else:
                    self.assert_error(response, 403)

    def test_swagger_is_open_and_lists_the_api(self):
        c = self.as_user()
        schema = c.get("/api/schema/?format=json")
        self.assertEqual(schema.status_code, 200)
        self.assertIn("/api/loans/{id}/", schema.json()["paths"])
        self.assertEqual(c.get("/api/docs/").status_code, 200)

    def test_client_sees_only_own_loans(self):
        c = self.as_user("anna")
        self.assertEqual(c.get(f"/api/loans/{self.loan_a.pk}/").status_code, 200)
        self.assert_error(c.get(f"/api/loans/{self.loan_b.pk}/"), 403)
        mine = c.get("/api/dashboard/").json()["my_loans"]
        self.assertEqual([row["id"] for row in mine], [self.loan_a.pk])

    def test_client_does_not_see_score_or_decisions(self):
        data = self.as_user("anna").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertIsNone(data["score"])
        self.assertIsNone(data["approval"])
        self.assertEqual(data["decisions"], [])
        self.assertEqual(data["score_lines"], [])
        self.assertTrue(data["installments"])
        staff = self.as_user("officer1").get(f"/api/loans/{self.loan_a.pk}/").json()
        self.assertIsNotNone(staff["score"])

    def test_collector_cannot_see_client_or_loan_details(self):
        c = self.as_user("collector")
        self.assert_error(c.get(f"/api/clients/{self.anna.pk}/"), 403)
        self.assert_error(c.get(f"/api/loans/{self.loan_a.pk}/"), 403)

    def test_collector_gets_name_phone_and_amount_but_no_iin(self):
        r = self.as_user("collector").get("/api/collections/")
        self.assertEqual(r.status_code, 200)
        rows = r.json()["results"]
        anna = next(row for row in rows if row["full_name"] == "Anna Client")
        self.assertEqual(set(anna), {"loan_id", "full_name", "phone", "overdue_amount", "days_past_due"})
        self.assertNotIn(self.anna.iin, r.content.decode())

    def test_collector_payment_list_has_no_client_name(self):
        rows = self.as_user("collector").get("/api/payments/").json()["results"]
        self.assertTrue(all(row["client_name"] is None for row in rows))

    def test_django_admin_only_for_admin_role(self):
        self.assertEqual(self.as_user("admin").get("/admin/").status_code, 200)
        for user in ("officer1", "risk", "collector"):
            self.assertEqual(self.as_user(user).get("/admin/").status_code, 302, user)

    def test_admin_site_cannot_edit_decisions_or_payments(self):
        c = self.as_user("admin")
        for model in ("loandecision", "payment", "installment"):
            self.assertEqual(c.get(f"/admin/loans/{model}/add/").status_code, 403, model)

    def test_post_needs_the_csrf_token_when_enforced(self):
        from rest_framework.test import APIClient

        c = APIClient(enforce_csrf_checks=True)
        self.assertTrue(c.login(username="officer1", password="Test12345!"))
        r = c.post("/api/loans/", {}, format="json")
        self.assert_error(r, 403, "csrf_failed")
        # with the token from /api/auth/csrf/ the same call reaches the validation
        token = c.get("/api/auth/csrf/").json()["csrfToken"]
        r = c.post("/api/loans/", {}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assert_error(r, 400, "validation_error")
