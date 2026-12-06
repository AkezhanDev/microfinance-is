"""The fixed-rules answers: when no model is available, the simple questions are still answered from the same read-only tools.

This is plain keyword matching and templates, labelled "fixed rules" in the answer. It is not AI and is never shown as AI.
"""
import re
from decimal import Decimal

from django.utils import translation

from ..models import Client, Loan
from ..reconcile import names
from . import guard, memo, tools

I = re.IGNORECASE
PATTERNS = {
    "payoff": re.compile(r"pay\s*off|close.*(early|loan)|early|досрочн|полност.*погаш|закрыть кредит|мерзімінен бұрын|толық өтеу", I),
    "next": re.compile(r"next|when.*pay|due date|следующ|когда.*плат|ближайш|келесі|қашан.*төле", I),
    "overdue": re.compile(r"overdue|late|past due|просроч|задолж|мерзімі өт|кешік", I),
    "history": re.compile(r"history|what did i pay|paid|истори|платил|оплат|тарих|төленген", I),
    "balance": re.compile(r"owe|balance|debt|how much|остат|долг|должен|сколько|қалдық|қарыз|қанша", I),
}
STAFF_PATTERNS = {
    "unmatched": re.compile(r"unmatched|bank rows|неразобр|не разобран|сәйкес келмейтін", I),
    "portfolio": re.compile(r"portfolio|summary|par30|портфел|сводк|қорытынды", I),
    "overdue_list": re.compile(r"overdue|late|просроч|мерзімі өт|кешік", I),
}


def kzt(value):
    """Money like on the pages: a space between thousands, cents only when there are cents (Decimal, never float)."""
    amount = Decimal(value).quantize(Decimal("0.01"))
    text = f"{amount:,.0f}" if amount == amount.to_integral_value() else f"{amount:,.2f}"
    return text.replace(",", " ")


def day(iso):
    """2026-08-17 -> 17.08.2026, like on the pages."""
    year, month, date_of_month = str(iso)[:10].split("-")
    return f"{date_of_month}.{month}.{year}"


def status_text(status, language):
    with translation.override(language):
        return str(Loan.Status(status).label)


def active_only(data):
    """Balance questions are about money still owed: an approved loan that is not paid out yet owes nothing."""
    return [r for r in data if r["status"] == Loan.Status.DISBURSED and r["balance"]]


def named_client(message):
    """The one client whose name is in the message (a staff question like "How much does Aigerim Bekova owe?").

    The lenient score: a word next to the surname ("owe", "қанша") must not hide the name. Two equal matches: none.
    """
    words = names.tokens(message)
    found = [(c, names.client_score(c.full_name, words, strict=False)) for c in Client.objects.all()]
    found = sorted([(c, s) for c, s in found if s >= 1.5], key=lambda pair: -pair[1])
    if not found or (len(found) > 1 and found[0][1] == found[1][1]):
        return None
    return found[0][0]


def borrower(scope, message, language, loan_id=None):
    """(text, used) or None when no rule fits. `loan_id`: the loan a staff member asked about."""
    for key, pattern in PATTERNS.items():
        if not pattern.search(message):
            continue
        if key == "balance":
            data = tools.get_loan(scope, loan_id)
            scope.used.append("get_loan"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "balance", language, loan=r["loan_id"], balance=kzt(r["balance"]["balance_kzt"])) for r in active_only(data)]
            if data and not lines:
                lines = [memo.text(memo.ANSWERS, "no_active", language)]
        elif key == "overdue":
            data = tools.get_loan(scope, loan_id)
            scope.used.append("get_loan"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "overdue", language, loan=r["loan_id"], overdue=kzt(r["balance"]["overdue_kzt"]), days=r["balance"]["days_past_due"])
                     if Decimal(r["balance"]["overdue_kzt"]) > 0 else memo.text(memo.ANSWERS, "no_overdue", language, loan=r["loan_id"])
                     for r in active_only(data)]
            if data and not lines:
                lines = [memo.text(memo.ANSWERS, "no_active", language)]
        elif key == "next":
            data = tools.get_unpaid_installments(scope, loan_id)
            scope.used.append("get_unpaid_installments"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "next", language, loan=r["loan_id"], amount=kzt(r["installments"][0]["left_kzt"]), date=day(r["installments"][0]["due_date"]))
                     if r["installments"] else memo.text(memo.ANSWERS, "nothing_unpaid", language, loan=r["loan_id"]) for r in data]
        elif key == "payoff":
            data = tools.get_payoff_quote(scope, loan_id)
            scope.used.append("get_payoff_quote"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "payoff", language, loan=r["loan_id"], total=kzt(r["total_kzt"])) for r in data if "total_kzt" in r]
            if data and not lines:
                lines = [memo.text(memo.ANSWERS, "no_active", language)]
        else:
            data = tools.get_payment_history(scope, loan_id)
            scope.used.append("get_payment_history"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "history_line", language, loan=r["loan_id"], amount=kzt(r["amount_kzt"]), date=day(r["paid_on"])) for r in data[:5]]
            lines = lines or [memo.text(memo.ANSWERS, "no_history", language)]
        return ("\n".join(lines) or memo.text(memo.ANSWERS, "no_loans", language)), scope.used
    return None


def staff(scope, message, language):
    numbers = guard.LOAN_REF.findall(message)
    if numbers:  # "balance of loan 106": the same answers as for a borrower, about this one loan
        return borrower(scope, message, language, loan_id=numbers[0]) or borrower(scope, "balance", language, loan_id=numbers[0])
    found = named_client(message)
    if found:
        client = tools.get_client_summary(scope, found.pk)
        scope.used.append("get_client_summary"); scope.results.append(str(client))
        loans = ", ".join(memo.text(memo.ANSWERS, "client_loan", language, loan=l["loan_id"], status=status_text(l["status"], language),
                                    balance=kzt(l["balance"]["balance_kzt"]) if l["balance"] else "0") for l in client["loans"]) or "-"
        return memo.text(memo.ANSWERS, "client", language, name=client["name"], income=kzt(client["monthly_income_kzt"]), loans=loans), scope.used
    for key, pattern in STAFF_PATTERNS.items():
        if not pattern.search(message):
            continue
        if key == "unmatched":
            data = tools.count_unmatched(scope)
            scope.used.append("count_unmatched"); scope.results.append(str(data))
            return memo.text(memo.ANSWERS, "unmatched", language, count=data["open_rows"]), scope.used
        if key == "portfolio":
            data = tools.get_portfolio_summary(scope)
            scope.used.append("get_portfolio_summary"); scope.results.append(str(data))
            return memo.text(memo.ANSWERS, "portfolio", language, active=data["active_loans"], late=data["late_loans"], overdue=kzt(data["overdue_amount"]), par=data["par30_percent"]), scope.used
        data = tools.list_overdue(scope)
        scope.used.append("list_overdue"); scope.results.append(str(data))
        lines = [memo.text(memo.ANSWERS, "overdue_list", language, loan=r["loan_id"], client=r["client"], days=r["days_past_due"], overdue=kzt(r["overdue_kzt"])) for r in data["loans"][:5]]
        return "\n".join(lines) or memo.text(memo.ANSWERS, "no_overdue_list", language), scope.used
    return None  # no loan number and no client name: the hint lists what can be asked (not "No loans found")


def answer(scope, message, language):
    if scope.staff:
        out = staff(scope, message, language)
    else:  # "my loan 106": the guard already checked that the number is one of the borrower's own loans
        numbers = guard.LOAN_REF.findall(message)
        out = borrower(scope, message, language, loan_id=numbers[0] if numbers else None)
    if out is None:
        return memo.text(memo.ANSWERS, "unknown_staff" if scope.staff else "unknown", language), []
    return out
