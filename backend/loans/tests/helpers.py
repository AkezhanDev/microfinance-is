"""Small helpers that build test data."""
from datetime import date, timedelta
from decimal import Decimal
from itertools import count

from django.contrib.auth import get_user_model
from django.utils import timezone

from loans import services
from loans.models import Client, Employee, Loan, LoanDecision, LoanProduct, Role

PASSWORD = "Test12345!"
_numbers = count(1)


def make_employee(username, role, name=None):
    user = get_user_model().objects.create_user(username=username, password=PASSWORD)
    return Employee.objects.create(user=user, full_name=name or username.title(), role=role)


def make_staff():
    """One person for every staff role."""
    return {
        "officer1": make_employee("officer1", Role.LOAN_OFFICER),
        "officer2": make_employee("officer2", Role.LOAN_OFFICER),
        "risk": make_employee("risk", Role.RISK_MANAGER),
        "collector": make_employee("collector", Role.COLLECTOR),
        "admin": make_employee("admin", Role.ADMIN),
    }


def make_product(name="Standard", rate="24", lo=50_000, hi=5_000_000, tmin=1, tmax=36):
    return LoanProduct.objects.create(
        name=name, rate_percent=Decimal(rate), min_amount_kzt=lo, max_amount_kzt=hi,
        min_term_months=tmin, max_term_months=tmax,
    )


def make_client(name="Test Client", income=500_000, iin=None):
    n = next(_numbers)
    return Client.objects.create(
        iin=iin or f"{900000000000 + n}", full_name=name, phone="+77010000000",
        city="Almaty", monthly_income_kzt=income,
    )


def make_active_loan(staff, client, product, amount=300_000, term=6, disbursed=None):
    """A loan that is approved and disbursed (payment plan exists)."""
    loan = services.create_loan(client, staff["officer1"], product, amount, term)
    services.decide(loan.pk, staff["officer2"], "approve")
    if loan.needs_risk_manager:
        services.decide(loan.pk, staff["risk"], "approve")
    services.disburse(loan.pk, staff["admin"].user, on_date=disbursed)
    return Loan.objects.get(pk=loan.pk)


def ago(days):
    return timezone.localdate() - timedelta(days=days)
