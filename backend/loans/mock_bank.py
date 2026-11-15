"""Demo bank. It plays the bank for the demo: no real money moves in this system.

1. The client asks to pay: a "payment intent" is saved (amount, code MB-XXXXXXXXXXXX, 30 minutes).
2. The client confirms on the Demo bank screen. Only now a normal payment is created, with bank_ref = code.
   The code is UNIQUE in payments, so a double confirm can never pay twice.
In real life the bank file (or a bank callback) with the same bank_ref would be posted by the import.
"""
import secrets
import string
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from . import services
from .models import Installment, Loan, LoanChange, PaymentIntent
from .services import ServiceError

LIFETIME = timedelta(minutes=30)
CODE_CHARS = string.ascii_uppercase + string.digits
Kind = PaymentIntent.Kind
Status = PaymentIntent.Status


def new_code():
    return "MB-" + "".join(secrets.choice(CODE_CHARS) for _i in range(12))


def next_payment(loan, on_date=None):
    """What the client pays with "Pay the next payment": the unpaid part of every overdue installment
    plus the unpaid part of the next installment that is not overdue yet.

    Returns None when nothing is left. "next" is None when only overdue installments are left.
    """
    today = on_date or timezone.localdate()
    overdue = Decimal("0.00")
    nxt = None
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED).order_by("number"):
        owed = inst.amount_due_kzt - inst.paid_kzt
        if owed <= 0:
            continue
        if inst.due_date < today:
            overdue += owed
        else:
            nxt = {"number": inst.number, "due_date": inst.due_date, "amount_kzt": owed}
            break
    total = overdue + (nxt["amount_kzt"] if nxt else Decimal("0.00"))
    if total <= 0:
        return None
    return {"total_kzt": total, "overdue_kzt": overdue, "next": nxt}


def amount_for(loan, kind):
    """The amount a request of this kind must have today. Raises ServiceError when it is not allowed."""
    if loan.status != Loan.Status.DISBURSED:
        raise ServiceError(_("Only an active loan can be paid."))
    if kind == Kind.EARLY_CLOSE:
        if loan.changes.filter(status=LoanChange.Status.PENDING).exists():
            raise ServiceError(_("This loan has a pending restructuring request."))
        return services.payoff_quote(loan)["total_kzt"]
    quote = next_payment(loan)
    if quote is None:
        raise ServiceError(_("There is nothing to pay on this loan."))
    return quote["total_kzt"]


def create_intent(loan_id, kind, user):
    """One open request per loan and kind: when a valid one exists, it is returned again."""
    with transaction.atomic():
        loan = Loan.objects.select_for_update().select_related("product").get(pk=loan_id)
        amount = amount_for(loan, kind)
        now = timezone.now()
        old = PaymentIntent.objects.filter(loan=loan, kind=kind, status=Status.PENDING).first()
        if old is not None:
            if old.expires_at > now:
                return old
            old.status = Status.EXPIRED
            old.save(update_fields=["status"])
        return PaymentIntent.objects.create(
            loan=loan, kind=kind, amount_kzt=amount, code=new_code(), created_by=user,
            expires_at=now + LIFETIME,
        )


def _why_not_valid(intent, loan, now):
    """"" when the request can still be paid, else a short reason."""
    if now >= intent.expires_at:
        return _("This payment request has expired.")
    try:
        amount = amount_for(loan, intent.kind)
    except ServiceError as error:
        return str(error)
    if amount != intent.amount_kzt:
        return _("The amount to pay has changed. Please start again.")
    return ""


def confirm_intent(code, user):
    """The client presses Confirm. Returns (intent, reason): reason is "" when paid.

    One transaction. The loan row and the request row are locked (loan first, always, so two
    requests cannot wait for each other). A second confirm of a paid request changes nothing.
    """
    first = PaymentIntent.objects.get(code=code)
    with transaction.atomic():
        loan = Loan.objects.select_for_update().select_related("product").get(pk=first.loan_id)
        intent = PaymentIntent.objects.select_for_update().get(pk=first.pk)
        if intent.status == Status.PAID:
            return intent, ""
        if intent.status == Status.EXPIRED:
            return intent, _("This payment request has expired.")
        if intent.status == Status.CANCELLED:
            raise ServiceError(_("This payment request was cancelled."))
        now = timezone.now()
        reason = _why_not_valid(intent, loan, now)
        if reason:  # nothing is paid; the request is closed and the page says why
            intent.status = Status.EXPIRED
            intent.save(update_fields=["status"])
            return intent, reason
        today = timezone.localdate()
        if intent.kind == Kind.INSTALLMENT:
            payment = services.post_payment(loan.pk, intent.amount_kzt, today, intent.code, user)
        else:
            payment = services._close_early_locked(  # noqa: SLF001 (shared core, no role check)
                loan, intent.amount_kzt, today, intent.code, user, ", via demo bank"
            )
        intent.status = Status.PAID
        intent.paid_at = now
        intent.payment = payment
        intent.save(update_fields=["status", "paid_at", "payment"])
        services.audit(user, "payment.mock_bank", intent, f"{intent.kind}, loan {loan.pk}, {intent.amount_kzt} KZT")
    return intent, ""


def cancel_intent(code):
    with transaction.atomic():
        first = PaymentIntent.objects.get(code=code)
        intent = PaymentIntent.objects.select_for_update().get(pk=first.pk)
        if intent.status == Status.PAID:
            raise ServiceError(_("This payment request is already paid."))
        if intent.status == Status.PENDING:
            intent.status = Status.CANCELLED
            intent.save(update_fields=["status"])
    return intent
