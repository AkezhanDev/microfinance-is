"""Read-only tools of the loan review: they read the file of ONE application and write nothing.

The loan (and so the client) is fixed by the code. The model has no argument it could change, so it cannot ask for
another client. The model never gets the name, city, phone, full IIN or any free text: only numbers, dates and statuses.
"""
import json
from dataclasses import dataclass, field
from decimal import Decimal

from django.db.models import Max

from .. import services
from ..models import Installment, Loan, LoanBalance, Payment

HISTORY_LIMIT = 10
LIMIT_PCT = 35  # the "check" limit of payment to income (the score uses the same numbers)


def money(value):
    return str(Decimal(value).quantize(Decimal("0.01")))


def get_application(loan):
    product = loan.product
    return {
        "loan_id": loan.pk, "product": product.name, "amount_kzt": money(loan.amount_kzt), "term_months": loan.term_months,
        "rate_percent": str(loan.rate_percent), "status": loan.status, "applied_on": loan.applied_at.date().isoformat(),
        "score": loan.score, "product_min_amount_kzt": money(product.min_amount_kzt),
        "product_max_amount_kzt": money(product.max_amount_kzt), "product_min_term_months": product.min_term_months,
        "product_max_term_months": product.max_term_months,
    }


def get_client(loan):
    """Income and the masked IIN only. No name, city, phone, full IIN, birth date, sex or age."""
    client = loan.client
    return {"iin_masked": client.masked_iin, "monthly_income_kzt": money(client.monthly_income_kzt),
            "customer_since": client.created_at.date().isoformat()}


def other_loans(loan):
    return Loan.objects.filter(client_id=loan.client_id).exclude(pk=loan.pk)


def get_loan_history(loan):
    """Other loans of the client, newest first (at most 10)."""
    rows = []
    balances = {b.loan_id: b for b in LoanBalance.objects.filter(loan__in=other_loans(loan))}
    for other in other_loans(loan).order_by("-applied_at", "-pk")[:HISTORY_LIMIT]:
        balance = balances.get(other.pk)
        rows.append({
            "loan_id": other.pk, "status": other.status, "amount_kzt": money(other.amount_kzt), "term_months": other.term_months,
            "applied_on": other.applied_at.date().isoformat(),
            "paid_late_installments": other.installments.filter(was_late=True).count(),
            "days_past_due": balance.days_past_due if balance else 0,
            "overdue_kzt": money(balance.overdue_amount) if balance else "0.00",
        })
    return rows


def get_payment_history(loan):
    """The last payments of the client on his other loans, and how many installments were late (all loans)."""
    payments = Payment.objects.filter(loan__client_id=loan.client_id).order_by("-paid_at", "-pk")[:HISTORY_LIMIT]
    late_now = Installment.objects.filter(loan__client_id=loan.client_id, status=Installment.Status.LATE).count()
    late_before = Installment.objects.filter(loan__client_id=loan.client_id, was_late=True).count()
    return {
        "last_payments": [{"loan_id": p.loan_id, "paid_on": p.paid_at.isoformat(), "amount_kzt": money(p.amount_kzt)} for p in payments],
        "overdue_installments_now": late_now, "installments_paid_or_ever_late": late_before,
    }


def get_affordability(loan):
    """The formula: payment / income. Same function as the score."""
    fit = services.affordability(loan.client.monthly_income_kzt, loan.amount_kzt, loan.rate_percent, loan.term_months)
    return {"payment_kzt": money(fit["payment"]), "income_kzt": money(fit["income"]), "payment_to_income_percent": fit["pct"],
            "limit_percent": LIMIT_PCT}


@dataclass
class Case:
    """Everything the tools returned for one application. `texts` are the JSON texts: the check of the model's numbers reads them."""

    loan: Loan
    application: dict = field(default_factory=dict)
    client: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    payments: dict = field(default_factory=dict)
    affordability: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)

    def parts(self):
        return {"application": self.application, "client": self.client, "loan_history": self.history,
                "payment_history": self.payments, "affordability": self.affordability}

    def texts(self):
        return [json.dumps(part, ensure_ascii=False) for part in self.parts().values()]

    def largest_earlier(self):
        return other_loans(self.loan).filter(status__in=(Loan.Status.DISBURSED, Loan.Status.CLOSED, Loan.Status.APPROVED)).aggregate(m=Max("amount_kzt"))["m"]


def collect(loan):
    case = Case(loan=loan)
    for name, tool, target in (("get_application", get_application, "application"), ("get_client", get_client, "client"),
                               ("get_loan_history", get_loan_history, "history"), ("get_payment_history", get_payment_history, "payments"),
                               ("get_affordability", get_affordability, "affordability")):
        setattr(case, target, tool(loan))
        case.steps.append(name)
    return case
