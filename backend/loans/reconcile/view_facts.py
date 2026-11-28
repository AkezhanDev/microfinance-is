"""Facts for the card of one suggestion. Read-only lookups of data that already exists: nothing is written.

The card (view.py, view_steps.py) is built from these facts and from the codes of the rules, never from the model.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from django.utils import timezone

from ..models import Installment, Loan
from . import checks, names, rules


@dataclass
class Facts:
    row: object
    loan: Loan | None = None
    client_name: str = ""
    status_word: str = ""               # active | closed | rejected | not_active
    balance: Decimal | None = None
    next_left: Decimal | None = None    # what is left of the nearest unpaid installment
    next_due: Decimal | None = None     # the whole nearest installment
    amount_vs_installment: str = ""     # "equal" | "different" | "" (no installment)
    can_post: tuple = (None, "")
    similar: list = field(default_factory=list)
    active_ids: list = field(default_factory=list)  # active loans of the one client named in the text
    text_ids: list = field(default_factory=list)    # loan numbers written in the text
    blank_text: bool = False


def status_word(loan):
    return {Loan.Status.DISBURSED: "active", Loan.Status.CLOSED: "closed", Loan.Status.REJECTED: "rejected"}.get(loan.status, "not_active")


def gather(row, loan_id, codes, today=None):
    """The facts of one row. `loan_id` is the loan of the suggestion (or None)."""
    today = today or timezone.localdate()
    facts = Facts(row=row, text_ids=rules.ids_in_text(row.description),
                  blank_text=not (row.description or "").strip() and not (row.raw_loan_ref or "").strip())
    if loan_id:
        loan = Loan.objects.select_related("client").filter(pk=loan_id).first()
        if loan:
            fill_loan(facts, loan, today)
    if not facts.loan and {"many_candidates", "name_match"} <= set(codes):
        client = names.unique_client(row.description)
        if client:
            facts.active_ids = sorted(client.loans.filter(status=Loan.Status.DISBURSED).values_list("pk", flat=True))
    return facts


def fill_loan(facts, loan, today):
    row = facts.row
    facts.loan, facts.client_name, facts.status_word = loan, loan.client.full_name, status_word(loan)
    facts.balance = checks.balance_of(loan) if loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED) else None
    if row.amount_kzt is None:
        return
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED).order_by("number"):
        left = inst.amount_due_kzt - inst.paid_kzt
        if left > 0:
            facts.next_left, facts.next_due = left, inst.amount_due_kzt
            facts.amount_vs_installment = "equal" if row.amount_kzt in (left, inst.amount_due_kzt) else "different"
            break
    if row.paid_at:
        facts.can_post = checks.can_post(loan, row.amount_kzt, row.paid_at, today)
        facts.similar = checks.similar_payments(loan.pk, row.amount_kzt, row.paid_at)


def money(value):
    """85000.00 -> "85 000", 85000.50 -> "85 000.50"."""
    if value is None:
        return "-"
    text = f"{Decimal(value):,.2f}".replace(",", " ")
    return text[:-3] if text.endswith(".00") else text
