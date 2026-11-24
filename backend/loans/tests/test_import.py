from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from loans import bank_import, services
from loans.models import Loan, Payment, UnmatchedPayment

from .helpers import ago, make_active_loan, make_client, make_product, make_staff


def csv_file(text, name="bank.csv"):
    return SimpleUploadedFile(name, text.encode("utf-8"), content_type="text/csv")


class BankImportTests(TestCase):
    def setUp(self):
        self.s = make_staff()
        self.user = self.s["collector"].user
        self.loan = make_active_loan(
            self.s, make_client(income=5_000_000), make_product(), 300_000, 6, disbursed=ago(70)
        )
        self.day = ago(5).isoformat()

    def run_import(self, body):
        return bank_import.import_payments_csv(csv_file("bank_ref,loan_id,amount_kzt,paid_at\n" + body), self.user)

    def test_good_rows_are_posted(self):
        res = self.run_import(f"A-1,{self.loan.pk},10000,{self.day}\nA-2,{self.loan.pk},5000,{self.day}\n")
        self.assertEqual((res.posted, res.duplicates, res.unmatched), (2, 0, 0))
        self.assertEqual(Payment.objects.count(), 2)

    def test_same_file_twice_is_safe(self):
        body = f"A-1,{self.loan.pk},10000,{self.day}\n"
        self.run_import(body)
        res = self.run_import(body)
        self.assertEqual((res.posted, res.duplicates), (0, 1))
        self.assertEqual(Payment.objects.count(), 1)
        paid = sum(i.paid_kzt for i in self.loan.installments.all())
        self.assertEqual(paid, Decimal("10000.00"))  # money was not counted twice

    def test_same_bank_ref_twice_in_one_file(self):
        res = self.run_import(f"A-1,{self.loan.pk},10000,{self.day}\nA-1,{self.loan.pk},10000,{self.day}\n")
        self.assertEqual((res.posted, res.duplicates), (1, 1))

    def test_amount_with_spaces_and_tg(self):
        res = self.run_import(f"A-1,{self.loan.pk},12 500 tg,{self.day}\n")
        self.assertEqual(res.posted, 1)
        self.assertEqual(Payment.objects.get().amount_kzt, Decimal("12500.00"))

    def test_bad_rows_go_to_unmatched(self):
        body = (
            f"U-1,999,1000,{self.day}\n"          # loan does not exist
            f"U-2,,1000,{self.day}\n"             # loan missing
            f"U-3,{self.loan.pk},abc,{self.day}\n"  # amount is not a number
            f"U-4,{self.loan.pk},-50,{self.day}\n"  # negative
            f"U-5,{self.loan.pk},1000,2999-01-01\n"  # future date
            f"U-6,{self.loan.pk},1000,not-a-date\n"
            f"U-7,{self.loan.pk},99999999,{self.day}\n"  # more than the debt
        )
        res = self.run_import(body)
        self.assertEqual((res.posted, res.unmatched), (0, 7))
        self.assertEqual(UnmatchedPayment.objects.filter(status="open").count(), 7)
        self.assertEqual(Payment.objects.count(), 0)

    def test_empty_bank_ref_is_invalid(self):
        res = self.run_import(f",{self.loan.pk},1000,{self.day}\n")
        self.assertEqual(res.invalid, 1)

    def test_closed_loan_does_not_take_money(self):
        services.post_payment(self.loan.pk, services.remaining_debt(self.loan), ago(1), "FULL")
        res = self.run_import(f"A-9,{self.loan.pk},1000,{self.day}\n")
        self.assertEqual(res.unmatched, 1)
        self.assertEqual(Loan.objects.get(pk=self.loan.pk).status, Loan.Status.CLOSED)

    def test_wrong_columns_and_bad_files(self):
        with self.assertRaises(services.ServiceError):
            bank_import.import_payments_csv(csv_file("a,b\n1,2\n"), self.user)
        with self.assertRaises(services.ServiceError):
            bank_import.import_payments_csv(
                SimpleUploadedFile("x.csv", b"\xff\xfe\x00bad", content_type="text/csv"), self.user
            )

    def test_semicolon_csv_and_dotted_dates(self):
        text = "bank_ref;loan_id;amount_kzt;paid_at\nS-1;%d;7000;%s\n" % (
            self.loan.pk, ago(3).strftime("%d.%m.%Y"),
        )
        res = bank_import.import_payments_csv(csv_file(text), self.user)
        self.assertEqual(res.posted, 1)

    def test_resolve_unmatched_posts_money_to_the_chosen_loan(self):
        self.run_import(f"U-1,999,1000,{self.day}\n")
        item = UnmatchedPayment.objects.get()
        services.resolve_unmatched(item.pk, self.loan.pk, self.user)
        item.refresh_from_db()
        self.assertEqual(item.status, UnmatchedPayment.Status.RESOLVED)
        self.assertEqual(item.resolved_payment.loan_id, self.loan.pk)
        with self.assertRaises(services.ServiceError):  # cannot be used twice
            services.resolve_unmatched(item.pk, self.loan.pk, self.user)
        # Importing the same file again does not create the row again.
        res = self.run_import(f"U-1,999,1000,{self.day}\n")
        self.assertEqual(res.duplicates, 1)

    def test_dismiss_unmatched(self):
        self.run_import(f"U-1,999,1000,{self.day}\n")
        item = UnmatchedPayment.objects.get()
        services.dismiss_unmatched(item.pk, self.user, "wrong bank")
        item.refresh_from_db()
        self.assertEqual(item.status, UnmatchedPayment.Status.DISMISSED)
        self.assertEqual(Payment.objects.count(), 0)

    def test_parse_amount_variants(self):
        for raw, expected in [("45000", "45000.00"), ("45 000 tg", "45000.00"), ("45,000.50", "45000.50"),
                              ("45000,5", "45000.50"), ("1 000 KZT", "1000.00"),
                              ("45,000", "45000.00"), ("1,500 tg", "1500.00"), ("1,234,567", "1234567.00"),
                              ("45000,50", "45000.50"), ("0,50", "0.50"), ("12,5", "12.50")]:
            self.assertEqual(bank_import.parse_amount(raw), Decimal(expected), raw)
        for bad in ["", "abc", "0", "-5", "NaN", "Infinity"]:
            with self.assertRaises(ValueError):
                bank_import.parse_amount(bad)
