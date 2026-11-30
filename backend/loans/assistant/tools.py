"""Read-only tools of the chat. The scope (who asks) is fixed by the code: a borrower's client comes from the login,
and no tool takes a client id from the model. A loan number from the model is checked against the borrower's own loans.
"""
import inspect
import json
from dataclasses import dataclass, field
from decimal import Decimal

from django.utils import timezone

from .. import mock_bank, services
from ..models import Client, Installment, Loan, LoanBalance, Payment, UnmatchedPayment
from ..reconcile import names
from ..text_checks import as_id

MAX_CHARS = 1500


@dataclass
class Scope:
    user: object
    role: str
    client: Client | None = None  # set for a borrower only
    used: list = field(default_factory=list)      # names of the tools that ran, in order
    results: list = field(default_factory=list)   # their JSON texts (the numbers of an answer are checked against them)
    denied: bool = False                          # the model asked for a loan that is not the borrower's

    @property
    def staff(self):
        return self.client is None


def money(value):
    return str(Decimal(value).quantize(Decimal("0.01")))


def loans_for(scope, loan_id):
    """The loans a tool works on: the asked one if it is allowed, else all loans of the borrower (at most 5)."""
    wanted = as_id(str(loan_id)) if loan_id not in (None, "") else None
    if scope.staff:
        return list(Loan.objects.filter(pk=wanted)) if wanted else []
    own = scope.client.loans.exclude(status__in=(Loan.Status.REJECTED,)).order_by("-pk")
    if wanted is None:
        return list(own[:5])
    found = list(own.filter(pk=wanted))
    scope.denied = scope.denied or not found
    return found


def balance_of(loan):
    b = LoanBalance.objects.filter(loan_id=loan.pk).first()
    if b is None:
        return None
    return {"total_due_kzt": money(b.total_due), "total_paid_kzt": money(b.total_paid), "balance_kzt": money(b.balance),
            "overdue_kzt": money(b.overdue_amount), "days_past_due": b.days_past_due}


def get_loan(scope, loan_id=None):
    return [{"loan_id": l.pk, "status": l.status, "amount_kzt": money(l.amount_kzt), "term_months": l.term_months,
             "rate_percent": str(l.rate_percent), "balance": balance_of(l)} for l in loans_for(scope, loan_id)]


def get_unpaid_installments(scope, loan_id=None):
    out = []
    for loan in loans_for(scope, loan_id):
        rows = loan.installments.exclude(status__in=(Installment.Status.PAID, Installment.Status.RESTRUCTURED)).order_by("number")[:4]
        out.append({"loan_id": loan.pk, "installments": [{"number": i.number, "due_date": i.due_date.isoformat(), "left_kzt": money(i.amount_due_kzt - i.paid_kzt),
                                                           "late": i.status == Installment.Status.LATE} for i in rows]})
    return out


def get_payoff_quote(scope, loan_id=None):
    out = []
    for loan in loans_for(scope, loan_id):
        if loan.status == Loan.Status.DISBURSED:
            quote = services.payoff_quote(loan, timezone.localdate())
            out.append({"loan_id": loan.pk, **{k: money(v) for k, v in quote.items()}})
        else:
            out.append({"loan_id": loan.pk, "error": "not_active"})
    return out


def get_payment_history(scope, loan_id=None):
    loans = loans_for(scope, loan_id)
    rows = Payment.objects.filter(loan__in=loans).order_by("-paid_at", "-pk")[:8]
    return [{"loan_id": p.loan_id, "paid_on": p.paid_at.isoformat(), "amount_kzt": money(p.amount_kzt)} for p in rows]


# ---- staff only
def find_client(scope, query=""):
    return [{"client_id": c.pk, "name": c.full_name, "loan_ids": list(c.loans.values_list("pk", flat=True)[:6])}
            for c, _s in names.match_clients(str(query)[:100], limit=3)]


def get_client_summary(scope, client_id=None):
    client = Client.objects.filter(pk=as_id(str(client_id))).first() if client_id not in (None, "") else None
    if client is None:
        return {"error": "not_found"}
    loans = [{"loan_id": l.pk, "status": l.status, "amount_kzt": money(l.amount_kzt), "balance": balance_of(l)} for l in client.loans.order_by("-pk")[:6]]
    return {"client_id": client.pk, "name": client.full_name, "monthly_income_kzt": money(client.monthly_income_kzt), "loans": loans}


def list_overdue(scope):
    rows = LoanBalance.objects.filter(loan__status=Loan.Status.DISBURSED, days_past_due__gt=0).select_related("loan__client").order_by("-days_past_due")[:8]
    return [{"loan_id": b.loan_id, "client": b.loan.client.full_name, "days_past_due": b.days_past_due, "overdue_kzt": money(b.overdue_amount)} for b in rows]


def get_portfolio_summary(scope):
    s = services.portfolio_summary()
    return {k: (money(v) if isinstance(v, Decimal) and k.endswith("amount") else str(v)) for k, v in s.items()}


def count_unmatched(scope):
    open_rows = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN)
    return {"open_rows": open_rows.count()}


def _fn(name, description, properties=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties or {}, "required": list(required), "additionalProperties": False}}}


LOAN_ID = {"loan_id": {"type": ["integer", "string"], "description": "A loan number. Leave it out for all loans of the person."}}
BORROWER = {
    "get_loan": (get_loan, _fn("get_loan", "Status and balance of the loans (overdue amount, days past due).", LOAN_ID)),
    "get_unpaid_installments": (get_unpaid_installments, _fn("get_unpaid_installments", "The next unpaid installments (at most 4 per loan).", LOAN_ID)),
    "get_payoff_quote": (get_payoff_quote, _fn("get_payoff_quote", "What it costs to close an active loan today.", LOAN_ID)),
    "get_payment_history": (get_payment_history, _fn("get_payment_history", "The last payments.", LOAN_ID)),
}
STAFF = {
    **BORROWER,
    "find_client": (find_client, _fn("find_client", "Find a client by name.", {"query": {"type": "string"}}, ["query"])),
    "get_client_summary": (get_client_summary, _fn("get_client_summary", "Income and loans of one client.", {"client_id": {"type": ["integer", "string"]}}, ["client_id"])),
    "list_overdue": (list_overdue, _fn("list_overdue", "The most overdue active loans (at most 8).")),
    "get_portfolio_summary": (get_portfolio_summary, _fn("get_portfolio_summary", "Totals of the portfolio: active loans, overdue amount, PAR30.")),
    "count_unmatched": (count_unmatched, _fn("count_unmatched", "How many bank rows wait for a manual match.")),
}


def registry(scope):
    return STAFF if scope.staff else BORROWER


def schemas(scope):
    return [schema for _fn_, schema in registry(scope).values()]


def run_tool(scope, name, arguments):
    """Runs one tool and returns its JSON text. An unknown tool or bad arguments give an error text, never an exception."""
    entry = registry(scope).get(name)
    if entry is None:
        return json.dumps({"error": "unknown_tool"})
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else dict(arguments or {})
        if not isinstance(args, dict):
            raise ValueError
        accepted = set(inspect.signature(entry[0]).parameters) - {"scope"}  # the scope is not an argument: unknown names are dropped
        args = {k: v for k, v in args.items() if k in accepted}
        data = entry[0](scope, **args)
    except (ValueError, TypeError):
        return json.dumps({"error": "bad_arguments"})
    text = json.dumps(data, ensure_ascii=False)[:MAX_CHARS]
    scope.used.append(name)
    scope.results.append(text)
    return text
