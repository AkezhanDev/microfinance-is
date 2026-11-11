"""Turns model objects into plain dicts for JSON. No rules here, only shaping."""
from django.utils.translation import gettext

from .. import services
from ..models import Loan, LoanChange, Role
from .helpers import local_date, local_iso, m


def translated(text):
    """A saved English reason (bank import message) in the language of the request."""
    return gettext(text) if text else text


def client_short(c):
    return {"id": c.pk, "full_name": c.full_name, "masked_iin": c.masked_iin, "phone": c.phone,
            "city": c.city, "monthly_income_kzt": m(c.monthly_income_kzt)}


def client_full(c):
    data = client_short(c)
    data.update(iin=c.iin, created_at=local_date(c.created_at))
    return data


def balance(bal):
    if bal is None:
        return None
    return {"total_due": m(bal.total_due), "total_paid": m(bal.total_paid), "balance": m(bal.balance),
            "overdue_amount": m(bal.overdue_amount), "days_past_due": bal.days_past_due}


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


def unmatched(u):
    return {"id": u.pk, "bank_ref": u.bank_ref, "raw_loan_ref": u.raw_loan_ref, "raw_amount": u.raw_amount,
            "raw_date": u.raw_date, "reason": translated(u.reason), "status": u.status, "note": u.note,
            "posted_to_loan": u.resolved_payment.loan_id if u.resolved_payment_id else None}


def audit_row(a):
    return {"id": a.pk, "created_at": local_iso(a.created_at), "user": a.user.username if a.user else None,
            "action": a.action, "object_type": a.object_type, "object_id": a.object_id, "detail": a.detail}


def product(p):
    return {"id": p.pk, "name": p.name, "rate_percent": m(p.rate_percent), "min_amount_kzt": m(p.min_amount_kzt),
            "max_amount_kzt": m(p.max_amount_kzt), "min_term_months": p.min_term_months,
            "max_term_months": p.max_term_months, "is_active": p.is_active, "description": p.description,
            "early_repayment_fee_percent": m(p.early_repayment_fee_percent)}


def late_row(r):
    return {**r, "overdue_amount": m(r["overdue_amount"])}


def user_row(user):
    employee = getattr(user, "employee", None)
    role = employee.role if employee else (Role.CLIENT if hasattr(user, "client_profile") else None)
    return {"id": user.pk, "username": user.username, "full_name": employee.full_name if employee else
            user.get_full_name(), "role": role, "is_active": user.is_active}


def import_result(result):
    return {"posted": result.posted, "duplicates": result.duplicates, "unmatched": result.unmatched,
            "invalid": result.invalid,
            "lines": [{"line": n, "outcome": o, "message": t} for n, o, t in result.lines]}


def pending_change_of(loan):
    return loan.changes.filter(status=LoanChange.Status.PENDING).first()
