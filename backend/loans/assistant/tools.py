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
PER_LOAN = ("get_loan", "get_unpaid_installments", "get_payoff_quote", "get_payment_history")  # these need a loan number from the model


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


def missing_id(scope, loan_id):
    """None when the model gave a usable loan number, else a plain answer for the model (never an exception, never a guess)."""
    if loan_id not in (None, "") and as_id(str(loan_id)) is not None:
        return None
    hint = "use find_client or list_overdue to get a loan number" if scope.staff else "use get_my_loans for a summary"
    return {"error": f"loan id is required, {hint}"}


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


def get_my_loans(scope):
    """The summary of a borrower: every loan with its balance, the next unpaid installment and the overdue amount, and the totals."""
    if scope.client is None:
        return {"error": "not_a_borrower"}
    loans, total, overdue = [], Decimal(0), Decimal(0)
    for loan in loans_for(scope, None):
        balance = balance_of(loan)
        nxt = loan.installments.exclude(status__in=(Installment.Status.PAID, Installment.Status.RESTRUCTURED)).order_by("number").first()
        loans.append({"loan_id": loan.pk, "status": loan.status, "amount_kzt": money(loan.amount_kzt), "balance": balance,
                      "next_installment": None if nxt is None else {"number": nxt.number, "due_date": nxt.due_date.isoformat(),
                                                                    "left_kzt": money(nxt.amount_due_kzt - nxt.paid_kzt), "late": nxt.status == Installment.Status.LATE}})
        if balance:
            total += Decimal(balance["balance_kzt"])
            overdue += Decimal(balance["overdue_kzt"])
    return {"loans_count": len(loans), "total_balance_kzt": money(total), "total_overdue_kzt": money(overdue), "loans": loans}


# ---- staff only
def find_client(scope, query=""):
    return [{"client_id": c.pk, "name": c.full_name, "loan_ids": list(c.loans.values_list("pk", flat=True)[:6])}
            for c, _s in names.match_clients(str(query)[:100], limit=3)]


def get_client_summary(scope, client_id=None):
    if client_id in (None, ""):
        return {"error": "client id is required, use find_client to get it"}  # the K18 case: a null from the model
    client = Client.objects.filter(pk=as_id(str(client_id))).first()
    if client is None:
        return {"error": "not_found"}
    loans = [{"loan_id": l.pk, "status": l.status, "amount_kzt": money(l.amount_kzt), "balance": balance_of(l)} for l in client.loans.order_by("-pk")[:6]]
    return {"client_id": client.pk, "name": client.full_name, "monthly_income_kzt": money(client.monthly_income_kzt), "loans": loans}


def list_overdue(scope):
    """The most overdue loans and how many loans are overdue in all ("count": the answer may say "1 loan is overdue",
    and every number of an answer must be in a tool result)."""
    late = LoanBalance.objects.filter(loan__status=Loan.Status.DISBURSED, days_past_due__gt=0)
    rows = late.select_related("loan__client").order_by("-days_past_due")[:8]
    return {"count": late.count(), "loans": [{"loan_id": b.loan_id, "client": b.loan.client.full_name, "days_past_due": b.days_past_due,
                                              "overdue_kzt": money(b.overdue_amount)} for b in rows]}


def get_portfolio_summary(scope):
    s = services.portfolio_summary()
    return {k: (money(v) if isinstance(v, Decimal) and k.endswith("amount") else str(v)) for k, v in s.items()}


def count_unmatched(scope):
    open_rows = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN)
    return {"open_rows": open_rows.count()}


def _fn(name, description, properties=None, required=()):
    # Extra arguments are allowed in the schema: run_tool drops unknown names itself. A strict schema made the
    # provider refuse the whole request (HTTP 400) when the model added one stray argument.
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties or {}, "required": list(required), "additionalProperties": True}}}


LOAN_ID = {"loan_id": {"type": ["integer", "string", "null"], "description": "A loan number. Needed. If you do not know it, do not call this tool."}}
COMMON = {
    "get_loan": (get_loan, _fn("get_loan", "Status and balance of ONE loan, only with its loan number.", LOAN_ID)),
    "get_unpaid_installments": (get_unpaid_installments, _fn("get_unpaid_installments", "The next unpaid installments of ONE loan (at most 4), only with its loan number.", LOAN_ID)),
    "get_payoff_quote": (get_payoff_quote, _fn("get_payoff_quote", "What it costs to close ONE active loan today, only with its loan number.", LOAN_ID)),
    "get_payment_history": (get_payment_history, _fn("get_payment_history", "The last payments of ONE loan, only with its loan number.", LOAN_ID)),
}
BORROWER = {
    "get_my_loans": (get_my_loans, _fn("get_my_loans", "Summary of all my loans: total balance, overdue amount, next unpaid installment, each loan with its number. Use it first for any question about my debt, balance or next payment. No arguments.")),
    **COMMON,
}
STAFF = {
    **COMMON,
    "find_client": (find_client, _fn("find_client", "Find a client by name.", {"query": {"type": "string"}}, ["query"])),
    "get_client_summary": (get_client_summary, _fn("get_client_summary", "Income and loans of one client, with the client number from find_client.",
                                                    {"client_id": {"type": ["integer", "string", "null"]}})),
    "list_overdue": (list_overdue, _fn("list_overdue", "How many active loans are overdue, and the most overdue of them (at most 8).")),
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
        missing = missing_id(scope, args.get("loan_id")) if name in PER_LOAN else None
        data = missing or entry[0](scope, **args)  # no loan number (or null): a plain text for the model, not an error
    except (ValueError, TypeError):
        return json.dumps({"error": "bad_arguments"})
    text = json.dumps(data, ensure_ascii=False)[:MAX_CHARS]
    scope.used.append(name)
    scope.results.append(text)
    return text
