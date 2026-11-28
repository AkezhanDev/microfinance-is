"""Read-only tools for the model (OpenAI function-calling format).

- The unmatched row is fixed by the run: no tool can ask for another row.
- A tool answers with at most about 300 tokens (1100 characters) and never with an IIN, a phone, a city or an income.
- A loan can be looked at only when the run "touched" it: the row points to it, or a search returned it.
- Unknown tools and bad arguments give an error object, never an exception.
"""
import json
import time
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from .. import services
from ..models import Installment, Loan
from . import checks, names, rules
from .providers import FINAL_ANSWER
from ..text_checks import as_int
from .ids import loan_number

MAX_RESULT_CHARS = 1100


def _fn(name, description, properties, required):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": required, "additionalProperties": False}}}


# The real model sometimes sends a number as text ("102"). The provider checks the call against this schema and refuses
# the whole answer (HTTP 400 tool_use_failed) when the type is wrong, so both are allowed here; our code reads both.
LOAN_ID = {"type": ["integer", "string"], "description": "The loan number"}

SCHEMAS = [
    _fn("find_clients", "Find clients by a name (any spelling, Latin or Cyrillic, initials allowed). Returns up to 5 clients with their loans.",
        {"query": {"type": "string", "description": "A name or part of a name"}}, ["query"]),
    _fn("get_loan", "Status, balance, overdue amount and days past due of one loan.",
        {"loan_id": LOAN_ID}, ["loan_id"]),
    _fn("get_unpaid_installments", "The next unpaid installments of a loan (at most 4).",
        {"loan_id": LOAN_ID}, ["loan_id"]),
    _fn("get_payoff_quote", "What it costs to close an active loan today.",
        {"loan_id": LOAN_ID}, ["loan_id"]),
    _fn("find_similar_payments", "Payments of the same loan with the same amount near the date of this bank row (to find duplicates).",
        {"loan_id": LOAN_ID, "amount_kzt": {"type": ["string", "number"]}, "days": {"type": ["integer", "string"], "description": "1 to 7"}},
        ["loan_id", "amount_kzt", "days"]),
    _fn(FINAL_ANSWER, "Send your final answer when you have the facts. Call it once. It ends the work.",
        {"action": {"type": "string", "enum": ["post_to_loan", "needs_human", "likely_duplicate", "reject"]},
         "loan_id": {"type": ["integer", "string", "null"], "description": "The loan number, or null"},
         "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
         "reasons": {"type": "array", "items": {"type": "string"}}, "risks": {"type": "array", "items": {"type": "string"}}},
        ["action", "loan_id", "confidence", "reasons", "risks"]),
]


class Context:
    """What one run has seen. The model cannot change it."""

    def __init__(self, row):
        self.row = row
        self.evidence = rules.evidence_loan_ids(row)  # loans the row points to
        self.allowed = set(self.evidence)             # loans the tools may show
        self.returned = set()                         # loans that appeared in a result
        self.refs = {}                                # client id -> "c1", "c2" (opaque names)
        self.steps = []                               # [{"tool", "ms"}]
        self.calls = []                               # the arguments the model sent
        self.results = []                             # the answers (text)


def _money(value):
    return f"{Decimal(value):.2f}"


def _error(code):
    return {"error": code}


def _loan(ctx, args):
    """The loan of a call, or an error object. Only touched loans are shown."""
    loan_id = loan_number(args.get("loan_id"))  # some models send numbers as text
    if loan_id is None:
        return None, _error("bad_arguments")
    if loan_id not in ctx.allowed:
        return None, _error("loan_not_available")
    loan = Loan.objects.select_related("product").filter(pk=loan_id).first()
    if loan is None:
        return None, _error("loan_not_found")
    ctx.returned.add(loan.pk)
    return loan, None


def in_the_text(query, description):
    """True when every word of the query comes from the bank text (a small typo is fine). The model cannot search for other names."""
    text_words = names.tokens(description)
    for word in names.tokens(query):
        if len(word) == 1:
            ok = any(w[:1] == word for w in text_words)
        else:
            ok = any(names.distance(word, w) <= 2 for w in text_words)
        if not ok:
            return False
    return True


def find_clients(ctx, args):
    query = args.get("query")
    if not isinstance(query, str) or len(query.strip()) < 3:
        return _error("bad_arguments")
    if not in_the_text(query, ctx.row.description):
        return _error("query_not_in_text")  # no walking through the client list: only names that the bank text has
    found = []
    for client, _score in names.match_clients(query[:80], limit=5):
        ref = ctx.refs.setdefault(client.pk, f"c{len(ctx.refs) + 1}")
        loans = list(client.loans.select_related("product").order_by("pk")[:4])
        ctx.allowed.update(l.pk for l in loans)
        ctx.returned.update(l.pk for l in loans)
        found.append({"client_ref": ref, "name": client.full_name,
                      "loans": [{"loan_id": l.pk, "product": l.product.name, "status": l.status} for l in loans]})
    return {"candidates": found}


def get_loan(ctx, args):
    loan, error = _loan(ctx, args)
    if error:
        return error
    out = {"loan_id": loan.pk, "status": loan.status, "product": loan.product.name}
    row = services.loan_balance(loan) if loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED) else None
    if row:
        out.update(balance_kzt=_money(row.balance), overdue_kzt=_money(row.overdue_amount), days_past_due=row.days_past_due)
    return out


def get_unpaid_installments(ctx, args):
    loan, error = _loan(ctx, args)
    if error:
        return error
    rows = []
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED).order_by("number"):
        if inst.amount_due_kzt - inst.paid_kzt > 0:
            rows.append({"number": inst.number, "due_date": inst.due_date.isoformat(),
                         "remaining_kzt": _money(inst.amount_due_kzt - inst.paid_kzt)})
    return {"loan_id": loan.pk, "installments": rows[:4]}


def get_payoff_quote(ctx, args):
    loan, error = _loan(ctx, args)
    if error:
        return error
    if loan.status != Loan.Status.DISBURSED:
        return _error("loan_not_active")
    quote = services.payoff_quote(loan, timezone.localdate())
    return {"loan_id": loan.pk, "payoff_total_kzt": _money(quote["total_kzt"]), "due_now_kzt": _money(quote["due_now_kzt"])}


def find_similar_payments(ctx, args):
    loan, error = _loan(ctx, args)
    if error:
        return error
    days = args.get("days")
    if isinstance(days, str):
        days = as_int(days.strip(), 2)  # some models send numbers as text
    try:
        amount = Decimal(str(args.get("amount_kzt")))
    except InvalidOperation:
        return _error("bad_arguments")
    if not amount.is_finite() or not 0 < amount < Decimal("1e12"):  # "NaN" and "1e999999" must not reach the database
        return _error("bad_arguments")
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 7:
        return _error("bad_arguments")
    found = checks.similar_payments(loan.pk, amount, ctx.row.paid_at, days)
    return {"loan_id": loan.pk, "payments": [
        {"bank_ref": p.bank_ref, "paid_at": p.paid_at.isoformat(), "amount_kzt": _money(p.amount_kzt)} for p in found]}


TOOLS = {f.__name__: f for f in (find_clients, get_loan, get_unpaid_installments, get_payoff_quote, find_similar_payments)}


def _fit(result):
    """The result as JSON text of at most MAX_RESULT_CHARS: long lists lose their last items."""
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    while len(text) > MAX_RESULT_CHARS:
        lists = [k for k, v in result.items() if isinstance(v, list) and v]
        if not lists:
            return json.dumps({"error": "too_long"})
        result[lists[-1]].pop()
        text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    return text


def short_info(name, result):
    """A few numbers about a tool result for the "what the agent did" list. Never a name, a phone or an amount of money."""
    if not isinstance(result, dict):
        return {}
    if "error" in result:
        return {"error": str(result["error"])[:30]}
    if name == "find_clients":
        return {"found": len(result.get("candidates", []))}
    info = {"loan_id": result.get("loan_id")} if isinstance(result.get("loan_id"), int) else {}
    if name == "get_loan":
        info["status"] = str(result.get("status", ""))[:20]
    elif name == "get_unpaid_installments":
        info["n"] = len(result.get("installments", []))
    elif name == "find_similar_payments":
        info["n"] = len(result.get("payments", []))
    return info


def run_tool(ctx, name, arguments):
    """Run one call of the model. `arguments` is a JSON text or a dict. Always returns a JSON text."""
    started = time.monotonic()
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else dict(arguments or {})
        if not isinstance(args, dict):
            raise ValueError("arguments must be an object")
    except (ValueError, TypeError):
        args, result = {}, _error("bad_arguments")
    else:
        func = TOOLS.get(name)
        try:
            result = func(ctx, args) if func else _error("unknown_tool")
        except Exception as exc:  # a tool must never break the run: the model gets an error object
            result = _error("tool_failed")
            args = {**args, "failed": type(exc).__name__}
    text = _fit(result)
    step = {"tool": name if name in TOOLS else "unknown", "ms": int((time.monotonic() - started) * 1000)}
    step["info"] = short_info(step["tool"], result)
    ctx.steps.append(step)
    ctx.calls.append({"tool": name, "args": args})
    ctx.results.append(text)
    return text
