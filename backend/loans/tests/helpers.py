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


def make_product(name="Standard", rate="24", lo=50_000, hi=5_000_000, tmin=1, tmax=36, fee="0"):
    return LoanProduct.objects.create(
        name=name, rate_percent=Decimal(rate), min_amount_kzt=lo, max_amount_kzt=hi,
        min_term_months=tmin, max_term_months=tmax, early_repayment_fee_percent=Decimal(fee),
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


def pay_off(loan, late=False, tag="PAY"):
    """Pay every installment of a loan, one by one: on its due date, or (late=True) today.

    A loan disbursed long ago, so all due dates are in the past. The loan is closed at the end.
    """
    for inst in list(loan.installments.order_by("number")):
        day = timezone.localdate() if late else inst.due_date
        services.post_payment(loan.pk, inst.amount_due_kzt, day, f"{tag}-{loan.pk}-{inst.number}", None, today=day)
    return Loan.objects.get(pk=loan.pk)


def closed_loan(staff, client, product, late=False, amount=200_000):
    """A closed loan: 6 months, disbursed 250 days ago, paid on time (or late)."""
    loan = make_active_loan(staff, client, product, amount, 6, disbursed=ago(250))
    return pay_off(loan, late=late)
