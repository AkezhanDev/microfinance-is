"""Three scenarios from the weekly review (test cases RV-01 .. RV-03), checked through the API."""
from django.core.files.uploadedfile import SimpleUploadedFile

from loans import services
from loans.models import Installment, Payment

from .api_base import ApiBase
from .helpers import ago


class ReviewScenarioTests(ApiBase):
    def upload(self, text):
        file = SimpleUploadedFile("bank.csv", text.encode("utf-8"), content_type="text/csv")
        return self.as_user("collector").post("/api/payments/import/", {"file": file}, format="multipart")

    def test_rv01_the_same_csv_twice_adds_no_payment(self):
        text = f"bank_ref,loan_id,amount_kzt,paid_at\nRV-1,{self.loan_a.pk},10000,{ago(3).isoformat()}\n"
        first = self.upload(text)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(Payment.objects.filter(bank_ref="RV-1").count(), 1)
        total = Payment.objects.count()
        second = self.upload(text)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(Payment.objects.count(), total)  # 0 new payments
        self.assertEqual(second.json()["posted"], 0)
        self.assertEqual(second.json()["duplicates"], 1)

    def test_rv02_paying_an_overdue_installment_keeps_was_late(self):
        services.refresh_installment_statuses()
        first = self.loan_a.installments.order_by("number").first()
        self.assertEqual((first.status, first.was_late), (Installment.Status.LATE, True))
        services.post_payment(self.loan_a.pk, first.amount_due_kzt, ago(0), "RV-2", None)
        first.refresh_from_db()
        self.assertEqual(first.status, Installment.Status.PAID)
        self.assertTrue(first.was_late)  # the memory of the delay stays after the payment

    def test_rv03_reports_are_closed_for_officer_and_client(self):
        for user in ("officer1", "anna"):
            self.assert_error(self.as_user(user).get("/api/reports/"), 403)
        for user in ("risk", "admin"):
            self.assertEqual(self.as_user(user).get("/api/reports/").status_code, 200)
