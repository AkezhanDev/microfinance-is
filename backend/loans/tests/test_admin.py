"""The Admin role: full CRUD for users (with roles), clients and products."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from loans import services
from loans.models import Client, Employee, Loan, LoanProduct, Role

from .helpers import PASSWORD, make_active_loan, make_client, make_product, make_staff


class AdminCrudTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.client.login(username="admin", password=PASSWORD)

    def test_admin_creates_a_user_with_a_role(self):
        r = self.client.post(
            "/admin/auth/user/add/",
            {
                "username": "newrisk", "password1": "Str0ng-Pass-77", "password2": "Str0ng-Pass-77",
                "employee-TOTAL_FORMS": "1", "employee-INITIAL_FORMS": "0",
                "employee-MIN_NUM_FORMS": "0", "employee-MAX_NUM_FORMS": "1",
                "employee-0-full_name": "New Risk", "employee-0-role": Role.RISK_MANAGER,
            },
        )
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["errors"])
        employee = Employee.objects.get(user__username="newrisk")
        self.assertEqual(employee.role, Role.RISK_MANAGER)
        self.assertFalse(employee.user.is_superuser)  # only the Admin role gets the admin site
        # The new person can log in and has the rights of the role.
        self.client.logout()
        self.assertTrue(self.client.login(username="newrisk", password="Str0ng-Pass-77"))
        self.assertEqual(self.client.get(reverse("reports")).status_code, 200)
        self.assertEqual(self.client.get(reverse("backup_page")).status_code, 403)

    def test_admin_role_gets_admin_site_rights(self):
        user = get_user_model().objects.create_user("boss", password=PASSWORD)
        Employee.objects.create(user=user, full_name="Boss", role=Role.ADMIN)
        user.refresh_from_db()
        self.assertTrue(user.is_staff and user.is_superuser)
        employee = user.employee
        employee.role = Role.COLLECTOR
        employee.save()
        user.refresh_from_db()
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_product_limit_change_is_used_by_new_applications(self):
        product = make_product("Standard", lo=50_000, hi=5_000_000)
        client = make_client(income=5_000_000)
        services.create_loan(client, self.s["officer1"], product, 4_000_000, 12)  # allowed now
        r = self.client.post(
            f"/admin/loans/loanproduct/{product.pk}/change/",
            {
                "name": "Standard", "rate_percent": "22.50", "min_amount_kzt": "50000",
                "max_amount_kzt": "1000000", "min_term_months": "1", "max_term_months": "36",
                "is_active": "on",
            },
        )
        self.assertEqual(r.status_code, 302)
        product.refresh_from_db()
        self.assertEqual(product.rate_percent, Decimal("22.50"))
        with self.assertRaises(services.ServiceError):
            services.create_loan(client, self.s["officer1"], product, 4_000_000, 12)
        loan = services.create_loan(client, self.s["officer1"], product, 500_000, 12)
        self.assertEqual(loan.rate_percent, Decimal("22.50"))  # new rate from the product

    def test_old_loans_keep_their_rate_when_product_changes(self):
        product = make_product("Standard", rate="24")
        client = make_client(income=5_000_000)
        loan = make_active_loan(self.s, client, product, 300_000, 6)
        product.rate_percent = Decimal("30")
        product.save()
        loan.refresh_from_db()
        self.assertEqual(loan.rate_percent, Decimal("24.00"))

    def test_client_without_loans_can_be_deleted_but_not_with_loans(self):
        lonely = make_client("Lonely")
        r = self.client.post(f"/admin/loans/client/{lonely.pk}/delete/", {"post": "yes"})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Client.objects.filter(pk=lonely.pk).exists())

        product = make_product()
        busy = make_client("Busy", income=5_000_000)
        make_active_loan(self.s, busy, product, 300_000, 6)
        self.client.post(f"/admin/loans/client/{busy.pk}/delete/", {"post": "yes"})
        self.assertTrue(Client.objects.filter(pk=busy.pk).exists())  # PROTECT keeps the history

    def test_money_records_are_read_only_in_admin(self):
        client = make_client(income=5_000_000)
        loan = make_active_loan(self.s, client, make_product(), 300_000, 6)
        r = self.client.post(f"/admin/loans/loan/{loan.pk}/change/", {"amount_kzt": "1"})
        self.assertIn(r.status_code, (302, 403))
        loan.refresh_from_db()
        self.assertEqual(loan.amount_kzt, Decimal("300000.00"))
        for model in ("payment", "installment", "loandecision", "auditlog"):
            self.assertEqual(self.client.get(f"/admin/loans/{model}/add/").status_code, 403, model)
