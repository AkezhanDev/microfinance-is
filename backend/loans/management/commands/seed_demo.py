"""Fill the database with demo data for the live demo.

    python manage.py seed_demo            # adds demo data (stops if it already exists)
    python manage.py seed_demo --reset    # wipes the loans tables first (demo only!)

All demo users have the same password. It is for the demo only: never use it in real life.
The password is "Demo12345!" unless the environment variable DEMO_PASSWORD is set (a public server
must set it). It is used only when a user is created: an existing user keeps the old password.
"""
import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction
from django.utils import timezone

from loans import services
from loans.models import (
    Client,
    Employee,
    Loan,
    LoanDecision,
    LoanProduct,
    Role,
)

DEFAULT_PASSWORD = "Demo12345!"
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD") or DEFAULT_PASSWORD

USERS = [
    # username, full name, role
    ("officer1", "Dana Sarsen", Role.LOAN_OFFICER),
    ("officer2", "Timur Bekov", Role.LOAN_OFFICER),
    ("risk", "Aliya Nurova", Role.RISK_MANAGER),
    ("collector", "Erlan Zhaksy", Role.COLLECTOR),
    ("admin", "System Admin", Role.ADMIN),
]

PRODUCTS = [
    # name, rate, min amount, max amount, min term, max term, early repayment fee (%), description
    ("Express", "30.00", 50_000, 500_000, 1, 6, "0.00",
     "Small and fast. For urgent needs, short term."),
    ("Standard", "24.00", 100_000, 2_000_000, 3, 24, "1.00",
     "Main product for a salaried client. Equal monthly payments."),
    ("Business", "20.00", 500_000, 10_000_000, 6, 36, "2.00",
     "Larger amount and longer term for a small business."),
]

CLIENTS = [
    # iin, name, phone, city, income
    ("990101300123", "Aigerim Bekova", "+77011234567", "Almaty", 450_000),
    ("880512400456", "Marat Seitkali", "+77025557788", "Astana", 600_000),
    ("950823500789", "Dana Omarova", "+77077771122", "Shymkent", 380_000),
    ("010315600321", "Nurlan Akhmetov", "+77471239900", "Karaganda", 120_000),
]


def months_back(today, months):
    return services.add_months(today, -months)


class Command(BaseCommand):
    help = "Creates demo users, products, clients and the Task 9 story (loans 101-106)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Wipe loans tables first.")
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Do nothing when data already exists (used when the server starts).",
        )

    def handle(self, *args, **opts):
        if opts["reset"]:
            self.reset()
        elif Loan.objects.exists() or Client.objects.exists():
            if opts["if_empty"]:
                self.stdout.write("Data already exists: demo data was not added.")
                return
            raise CommandError("Data already exists. Use --reset to start again (demo only).")
        with transaction.atomic():
            self.build()
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        # A password chosen by the owner must not end up in the server log.
        shown = DEMO_PASSWORD if DEMO_PASSWORD == DEFAULT_PASSWORD else "the value of DEMO_PASSWORD"
        self.stdout.write("Logins (password for all: %s):" % shown)
        for username, name, role in USERS:
            self.stdout.write(f"  {username:10} {role:13} {name}")
        self.stdout.write("  client1    client        Aigerim Bekova (sees only her loans)")

    # -------------------------------------------------------------- helpers

    def reset(self):
        tables = [
            "audit_log", "unmatched_payments", "loan_changes", "payments", "installments",
            "loan_decisions", "loans", "loan_products", "clients", "employees",
        ]
        with connection.cursor() as cur:
            # TRUNCATE is used because the database blocks DELETE on decisions and payments.
            cur.execute("TRUNCATE " + ", ".join(tables) + " RESTART IDENTITY CASCADE")
        get_user_model().objects.filter(
            username__in=[u[0] for u in USERS] + ["client1"]
        ).delete()

    def make_user(self, username, full_name):
        User = get_user_model()
        first, _, last = full_name.partition(" ")
        user = User.objects.create_user(
            username=username, password=DEMO_PASSWORD, first_name=first, last_name=last
        )
        return user

    def make_loan(self, pk, client, officer, product, amount, term, applied_days_ago):
        score, notes = services.score_application(client, Decimal(amount), term, product.rate_percent)
        return Loan.objects.create(
            loan_id=pk,
            client=client,
            officer=officer,
            product=product,
            amount_kzt=Decimal(amount),
            term_months=term,
            rate_percent=product.rate_percent,
            score=score,
            score_notes=notes,
            applied_at=timezone.now() - timedelta(days=applied_days_ago),
        )

    def decide_at(self, loan, employee, decision, when, comment=""):
        # Written directly, because we need an old date. The DB trigger still checks the rules.
        LoanDecision.objects.create(
            loan=loan, employee=employee, decision=decision, comment=comment, decided_at=when
        )

    def pay(self, loan, amount, day, ref, user):
        services.post_payment(loan.pk, Decimal(amount), day, ref, user)

    def pay_installments(self, loan, how_many, start_ref, user):
        """Client pays the first N installments exactly on the due date."""
        for inst in list(loan.installments.order_by("number")[:how_many]):
            self.pay(loan, inst.amount_due_kzt, inst.due_date, f"{start_ref}-{inst.number:02d}", user)

    # ---------------------------------------------------------------- build

    def build(self):
        today = timezone.localdate()
        emp = {}
        for username, name, role in USERS:
            user = self.make_user(username, name)
            emp[username] = Employee.objects.create(user=user, full_name=name, role=role)
        admin_user = emp["admin"].user
        collector_user = emp["collector"].user

        prod = {}
        for name, rate, lo, hi, tmin, tmax, fee, text in PRODUCTS:
            prod[name] = LoanProduct.objects.create(
                name=name, rate_percent=Decimal(rate), min_amount_kzt=lo, max_amount_kzt=hi,
                min_term_months=tmin, max_term_months=tmax,
                early_repayment_fee_percent=Decimal(fee), description=text,
            )

        cl = {}
        for iin, name, phone, city, income in CLIENTS:
            cl[name] = Client.objects.create(
                iin=iin, full_name=name, phone=phone, city=city, monthly_income_kzt=income
            )
        client_user = self.make_user("client1", "Aigerim Bekova")
        cl["Aigerim Bekova"].user = client_user
        cl["Aigerim Bekova"].save(update_fields=["user"])

        o1, o2, risk = emp["officer1"], emp["officer2"], emp["risk"]

        # --- Loan 101: good client. 12 months, 4 installments paid on time.
        disb = months_back(today, 4) - timedelta(days=3)
        l101 = self.make_loan(101, cl["Aigerim Bekova"], o1, prod["Standard"], 500_000, 12, 125)
        self.decide_at(l101, o2, "approve", timezone.now() - timedelta(days=124), "Stable income")
        l101.status = Loan.Status.APPROVED
        l101.save(update_fields=["status"])
        services.disburse(101, admin_user, on_date=disb)
        self.pay_installments(Loan.objects.get(pk=101), 4, "KASPI-101", collector_user)

        # --- Loan 102: big loan (two approvers, one is the risk manager). Late about 80 days.
        due3 = today - timedelta(days=80)
        disb = months_back(due3, 3)
        l102 = self.make_loan(102, cl["Marat Seitkali"], o1, prod["Business"], 1_200_000, 12, 200)
        self.decide_at(l102, o2, "approve", timezone.now() - timedelta(days=199), "Business is stable")
        self.decide_at(l102, risk, "approve", timezone.now() - timedelta(days=198), "Limit ok")
        l102.status = Loan.Status.APPROVED
        l102.save(update_fields=["status"])
        services.disburse(102, admin_user, on_date=disb)
        self.pay_installments(Loan.objects.get(pk=102), 2, "HALYK-102", collector_user)

        # --- Loan 103: small delay (about 10 days). One installment was paid only in part.
        due2 = today - timedelta(days=10)
        disb = months_back(due2, 2)
        l103 = self.make_loan(103, cl["Dana Omarova"], o2, prod["Standard"], 300_000, 6, 90)
        self.decide_at(l103, o1, "approve", timezone.now() - timedelta(days=89))
        l103.status = Loan.Status.APPROVED
        l103.save(update_fields=["status"])
        services.disburse(103, admin_user, on_date=disb)
        loan103 = Loan.objects.get(pk=103)
        first = loan103.installments.get(number=1)
        self.pay(loan103, first.amount_due_kzt, first.due_date, "KASPI-103-01", collector_user)
        second = loan103.installments.get(number=2)
        self.pay(loan103, second.amount_due_kzt / 2, second.due_date, "KASPI-103-02", collector_user)

        # --- Loan 104: rejected. Low income, high score risk.
        l104 = self.make_loan(104, cl["Nurlan Akhmetov"], o1, prod["Standard"], 900_000, 12, 40)
        self.decide_at(l104, risk, "reject", timezone.now() - timedelta(days=39), "Payment is too big for income")
        l104.status = Loan.Status.REJECTED
        l104.save(update_fields=["status"])

        # --- Loan 105: new application over 1 000 000: waits for two approvers.
        self.make_loan(105, cl["Dana Omarova"], o1, prod["Business"], 1_500_000, 18, 1)

        # --- Loan 106: approved, waits for disbursement.
        l106 = self.make_loan(106, cl["Aigerim Bekova"], o1, prod["Express"], 250_000, 3, 2)
        self.decide_at(l106, o2, "approve", timezone.now() - timedelta(days=1), "Repeat client")
        l106.status = Loan.Status.APPROVED
        l106.save(update_fields=["status"])

        # --- Bank import leftovers: two rows nobody could match.
        from loans.models import UnmatchedPayment

        UnmatchedPayment.objects.create(
            bank_ref="KASPI-UNK-001", raw_loan_ref="999", raw_amount="45 000 tg",
            raw_date=str(today - timedelta(days=2)), amount_kzt=Decimal("45000"),
            paid_at=today - timedelta(days=2), reason="Loan not found",
        )
        UnmatchedPayment.objects.create(
            bank_ref="HALYK-UNK-002", raw_loan_ref="", raw_amount="30000",
            raw_date=str(today - timedelta(days=1)), amount_kzt=Decimal("30000"),
            paid_at=today - timedelta(days=1), reason="Loan number is missing",
        )

        services.refresh_installment_statuses()
        services.audit(admin_user, "seed.demo", detail="demo data created")

        # Loans got explicit numbers 101..106: move the counter so new loans start from 107.
        with connection.cursor() as cur:
            for sql in connection.ops.sequence_reset_sql(no_style(), [Loan]):
                cur.execute(sql)
