"""Turns model objects into plain dicts for JSON. No rules here, only shaping."""
import re
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone, translation
from django.utils.translation import gettext

from .. import mock_bank, services
from ..models import Loan, LoanChange, Role
from .helpers import local_date, local_iso, m


NOT_ACTIVE = re.compile(r"^Loan is not active \(status: (.+)\)\.$")


def translated(text):
    """A saved English reason (bank import message) in the language of the request."""
    if not text:
        return text
    found = NOT_ACTIVE.match(text)  # this message has a part that changes: the status is translated by itself
    if found:
        return gettext("Loan is not active (status: %(status)s).") % {"status": gettext(found.group(1))}
    return gettext(text)


def client_short(c):
    return {"id": c.pk, "full_name": c.full_name, "masked_iin": c.masked_iin, "phone": c.phone,
            "city": c.city, "monthly_income_kzt": m(c.monthly_income_kzt)}


def client_full(c):
    data = client_short(c)
    data.update(iin=c.iin, created_at=local_date(c.created_at))
    return data


def balance(bal, loan=None):
    """The balance box. `total_paid` is the money really paid (the payments, with the early repayment fee), when the loan is known."""
    if bal is None:
        return None
    paid_percent = int(bal.total_paid * 100 / bal.total_due) if bal.total_due else 0  # for the progress bar
    paid = loan.payments.aggregate(s=Sum("amount_kzt"))["s"] or 0 if loan is not None else bal.total_paid
    return {"total_due": m(bal.total_due), "total_paid": m(paid), "balance": m(bal.balance),
            "overdue_amount": m(bal.overdue_amount), "days_past_due": bal.days_past_due,
            "paid_percent": paid_percent}


def loan_row(loan, bal=None):
    """One row of a loan table (list, client page, dashboard)."""
    shows_balance = bal is not None and loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED)
    return {
        "id": loan.pk,
        "client_id": loan.client_id,
        "client_name": loan.client.full_name,
        "product": loan.product.name,
        "amount_kzt": m(loan.amount_kzt),
        "term_months": loan.term_months,
        "status": loan.status,
        "balance": m(bal.balance) if shows_balance else None,
        "days_past_due": bal.days_past_due if bal is not None and loan.status == Loan.Status.DISBURSED else None,
    }


def loan_rows(loans):
    loans = list(loans)
    bals = services.balances_for(loan.pk for loan in loans)
    return [loan_row(loan, bals.get(loan.pk)) for loan in loans]


def next_payment(quote):
    """The answer of mock_bank.next_payment() as JSON (None stays None)."""
    if quote is None:
        return None
    nxt = quote["next"]
    return {"total_kzt": m(quote["total_kzt"]), "overdue_kzt": m(quote["overdue_kzt"]),
            "next": {"number": nxt["number"], "due_date": nxt["due_date"].isoformat(),
                     "amount_kzt": m(nxt["amount_kzt"])} if nxt else None}


def due_info(loan, today=None):
    """Days from today to the next unpaid installment (negative = overdue) and its date. (None, None) when nothing is due.

    "Next unpaid" is the oldest installment that still has money to pay: it can be overdue.
    """
    if loan.status != Loan.Status.DISBURSED:
        return None, None
    today = today or timezone.localdate()
    for inst in loan.installments.exclude(status="restructured").order_by("number"):
        if inst.amount_due_kzt - inst.paid_kzt > 0:
            return (inst.due_date - today).days, inst.due_date.isoformat()
    return None, None


def principal_progress(installments):
    """Paid and left principal for the progress chart.

    Same convention as services.payoff_quote: the money paid for an installment counts against its principal first,
    so the "principal left" here and the one in the payoff quote are the same number.
    """
    total = paid = Decimal("0")
    for i in installments:
        if i.status == "restructured":
            continue
        total += i.principal_kzt
        paid += min(i.principal_kzt, i.paid_kzt)
    return {"total_kzt": m(services.money(total)), "paid_kzt": m(services.money(paid)), "left_kzt": m(services.money(total - paid))}


def review_progress(loan):
    """How many approvals a loan under review has. Only numbers: no names, no score, no comments."""
    if loan.status != Loan.Status.APPLIED:
        return None
    state = services.approval_state(loan)
    return {"have": state["have"], "need": state["need"]}


def client_loan_cards(loans):
    """The loan cards on the client dashboard: the table row plus progress and the next payment."""
    loans = list(loans)
    bals = services.balances_for(loan.pk for loan in loans)
    cards = []
    for loan in loans:
        bal = bals.get(loan.pk)
        active = loan.status == Loan.Status.DISBURSED
        shown = balance(bal, loan) if loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED) else None
        cards.append({
            **loan_row(loan, bal),
            "paid_percent": shown["paid_percent"] if shown else 0,
            "overdue_amount": shown["overdue_amount"] if shown and active else None,
            "next_payment": next_payment(mock_bank.next_payment(loan)) if active else None,
            "review_progress": review_progress(loan),
            "awaiting_disbursement": loan.status == Loan.Status.APPROVED,
            **dict(zip(("days_to_next_payment", "next_payment_due_date"), due_info(loan))),
        })
    return cards


def short_loan(loan):
    return {"id": loan.pk, "client_name": loan.client.full_name, "amount_kzt": m(loan.amount_kzt),
            "status": loan.status}


def installment(i):
    return {"number": i.number, "due_date": i.due_date.isoformat(), "principal_kzt": m(i.principal_kzt),
            "interest_kzt": m(i.interest_kzt), "amount_due_kzt": m(i.amount_due_kzt),
            "paid_kzt": m(i.paid_kzt), "status": i.status}


def decision(d):
    return {"decision": d.decision, "employee": d.employee.full_name,
            "decided_at": local_iso(d.decided_at), "comment": d.comment}


def change(c):
    return {"id": c.pk, "loan_id": c.loan_id, "status": c.status, "requested_by": c.requested_by.full_name,
            "decided_by": c.decided_by.full_name if c.decided_by else None,
            "old_term_months": c.old_term_months, "new_term_months": c.new_term_months,
            "remaining_kzt": m(c.remaining_kzt), "comment": c.comment,
            "requested_at": local_date(c.requested_at)}


def payment(p, with_client=True):
    return {"id": p.pk, "paid_at": p.paid_at.isoformat(), "bank_ref": p.bank_ref, "loan_id": p.loan_id,
            "client_name": p.loan.client.full_name if with_client else None, "amount_kzt": m(p.amount_kzt)}


def unmatched(u, suggestion=None):
    """`suggestion` is the last saved AI suggestion of the row (or None)."""
    return {"id": u.pk, "bank_ref": u.bank_ref, "raw_loan_ref": u.raw_loan_ref, "raw_amount": u.raw_amount,
            "raw_date": u.raw_date, "reason": translated(u.reason), "status": u.status, "note": u.note,
            "description": u.description, "suggestion": suggestion,
            "posted_to_loan": u.resolved_payment.loan_id if u.resolved_payment_id else None}


def audit_row(a):
    return {"id": a.pk, "created_at": local_iso(a.created_at), "user": a.user.username if a.user else None,
            "action": a.action, "object_type": a.object_type, "object_id": a.object_id, "detail": a.detail}


def product(p):
    # "description" is in the language of the request (English when that text is blank).
    # The three raw texts are for the Products admin page, which edits all of them.
    language = (translation.get_language() or "en")[:2]
    text = {"ru": p.description_ru, "kk": p.description_kk}.get(language) or p.description
    return {"id": p.pk, "name": p.name, "rate_percent": m(p.rate_percent), "min_amount_kzt": m(p.min_amount_kzt),
            "max_amount_kzt": m(p.max_amount_kzt), "min_term_months": p.min_term_months,
            "max_term_months": p.max_term_months, "is_active": p.is_active, "description": text,
            "description_en": p.description, "description_ru": p.description_ru,
            "description_kk": p.description_kk,
            "early_repayment_fee_percent": m(p.early_repayment_fee_percent)}


def late_row(r):
    return {**r, "overdue_amount": m(r["overdue_amount"])}


def user_row(user):
    employee = getattr(user, "employee", None)
    role = employee.role if employee else (Role.CLIENT if hasattr(user, "client_profile") else None)
    return {"id": user.pk, "username": user.username, "full_name": employee.full_name if employee else
            user.get_full_name(), "role": role, "is_active": user.is_active}


def import_line(text, values):
    """One line of the import result in the reader's language. A reason inside it is translated by itself."""
    values = {k: (translated(v) if k == "reason" else v) for k, v in values.items()}
    return gettext(text) % values if values else gettext(text)


def import_result(result):
    return {"posted": result.posted, "duplicates": result.duplicates, "unmatched": result.unmatched,
            "invalid": result.invalid,
            "lines": [{"line": n, "outcome": o, "message": import_line(t, v)} for n, o, t, v in result.lines]}


def pending_change_of(loan):
    return loan.changes.filter(status=LoanChange.Status.PENDING).first()
