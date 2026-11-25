"""Read-only checks on a loan. Nothing here writes to the database.

`can_post` repeats the checks of services.post_payment, so a suggestion is never made for a payment
that the real posting would refuse.
"""
from datetime import timedelta

from django.utils import timezone

from .. import mock_bank, services
from ..models import Installment, Loan, Payment

SIMILAR_DAYS = 3


def balance_of(loan):
    row = services.loan_balance(loan)
    return row.balance if row else None


def can_post(loan, amount, paid_at, today=None):
    """(True, "") when post_payment would accept the payment, else (False, code)."""
    today = today or timezone.localdate()
    if amount is None or amount <= 0:
        return False, "no_amount"
    if paid_at is None or paid_at > today:
        return False, "future_date"
    if loan.status in (Loan.Status.CLOSED, Loan.Status.REJECTED):
        return False, "loan_closed"
    if loan.status != Loan.Status.DISBURSED:
        return False, "loan_not_active"
    balance = balance_of(loan)
    if balance is not None and amount > balance:
        return False, "over_balance"
    return True, ""


def amount_kind(loan, amount, today=None):
    """"installment" (an unpaid installment, or what "pay the next payment" costs), "payoff" or "other"."""
    today = today or timezone.localdate()
    if loan.status != Loan.Status.DISBURSED:
        return "other"
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED).order_by("number"):
        if inst.amount_due_kzt - inst.paid_kzt == amount:
            return "installment"
    nxt = mock_bank.next_payment(loan, today)
    if nxt and nxt["total_kzt"] == amount:
        return "installment"
    if services.payoff_quote(loan, today)["total_kzt"] == amount:
        return "payoff"
    return "other"


def similar_payments(loan_id, amount, paid_at, days=SIMILAR_DAYS):
    """Payments of the same loan with the same amount within `days` of the bank date (at most 7 days)."""
    if amount is None or paid_at is None:
        return []
    days = max(0, min(int(days), 7))
    low, high = paid_at - timedelta(days=days), paid_at + timedelta(days=days)
    found = Payment.objects.filter(loan_id=loan_id, amount_kzt=amount, paid_at__range=(low, high))
    return list(found.order_by("-paid_at")[:5])



def nearest_installment_matches(loan, amount):
    """True when the amount equals the nearest planned installment of the loan (what is left of it, or the whole one).

    The nearest installment is the first one that is not fully paid. Decimal is compared as it is, no rounding.
    """
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED).order_by("number"):
        left = inst.amount_due_kzt - inst.paid_kzt
        if left > 0:
            return amount in (left, inst.amount_due_kzt)
    return False
