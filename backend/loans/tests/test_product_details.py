"""The loan product keeps more detail: a description and an early repayment fee."""
from decimal import Decimal

from django.db import IntegrityError, transaction

from loans.models import LoanProduct

from .api_base import ApiBase


class ProductDetailsTests(ApiBase):
    BODY = {"name": "Mini", "rate_percent": "20", "min_amount_kzt": "10000", "max_amount_kzt": "90000",
            "min_term_months": 1, "max_term_months": 6}

    def test_details_are_saved_and_shown(self):
        admin = self.as_user("admin")
        body = {**self.BODY, "description": "Small loan for a short time", "early_repayment_fee_percent": "1.50"}
        r = admin.post("/api/products/", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["description"], "Small loan for a short time")
        self.assertEqual(r.json()["early_repayment_fee_percent"], "1.50")
        listed = {p["name"]: p for p in admin.get("/api/products/").json()}
        self.assertEqual(listed["Mini"]["early_repayment_fee_percent"], "1.50")

    def test_new_fields_have_safe_defaults(self):
        r = self.as_user("admin").post("/api/products/", self.BODY, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["description"], "")
        self.assertEqual(r.json()["early_repayment_fee_percent"], "0.00")

    def test_details_can_be_changed(self):
        admin = self.as_user("admin")
        r = admin.patch(f"/api/products/{self.product.pk}/",
                        {"description": "New text", "early_repayment_fee_percent": "2"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, "New text")
        self.assertEqual(self.product.early_repayment_fee_percent, Decimal("2.00"))

    def test_fee_must_be_between_0_and_100(self):
        admin = self.as_user("admin")
        for bad in ("-1", "100.5", "abc"):
            r = admin.post("/api/products/", {**self.BODY, "early_repayment_fee_percent": bad}, format="json")
            body = self.assert_error(r, 400, "validation_error")
            self.assertIn("early_repayment_fee_percent", body["fields"])

    def test_the_database_refuses_a_fee_over_100(self):
        # the same rule is a CHECK constraint, so a program with a bug cannot break it
        with self.assertRaises(IntegrityError), transaction.atomic():
            LoanProduct.objects.filter(pk=self.product.pk).update(early_repayment_fee_percent=Decimal("101"))

    def test_officer_sees_the_details_but_cannot_change_them(self):
        officer = self.as_user("officer1")
        self.assertIn("description", officer.get("/api/products/?active=1").json()[0])
        self.assert_error(
            officer.patch(f"/api/products/{self.product.pk}/", {"description": "x"}, format="json"), 403)
        self.assertEqual(LoanProduct.objects.get(pk=self.product.pk).description, "")
