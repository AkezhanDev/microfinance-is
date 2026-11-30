"""The fixed-rules answers: when no model is available, the simple questions are still answered from the same read-only tools.

This is plain keyword matching and templates, labelled "fixed rules" in the answer. It is not AI and is never shown as AI.
"""
import re

from ..reconcile import names
from . import memo, tools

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
    return f"{float(value):,.0f}" if float(value) == int(float(value)) else f"{float(value):,.2f}"


def borrower(scope, message, language):
    """(text, used) or None when no rule fits."""
    for key, pattern in PATTERNS.items():
        if not pattern.search(message):
            continue
        if key == "balance":
            data = tools.get_loan(scope)
            scope.used.append("get_loan"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "balance", language, loan=r["loan_id"], balance=kzt(r["balance"]["balance_kzt"])) for r in data if r["balance"]]
        elif key == "overdue":
            data = tools.get_loan(scope)
            scope.used.append("get_loan"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "overdue", language, loan=r["loan_id"], overdue=kzt(r["balance"]["overdue_kzt"]), days=r["balance"]["days_past_due"])
                     if float(r["balance"]["overdue_kzt"]) > 0 else memo.text(memo.ANSWERS, "no_overdue", language, loan=r["loan_id"]) for r in data if r["balance"]]
        elif key == "next":
            data = tools.get_unpaid_installments(scope)
            scope.used.append("get_unpaid_installments"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "next", language, loan=r["loan_id"], amount=kzt(r["installments"][0]["left_kzt"]), date=r["installments"][0]["due_date"])
                     if r["installments"] else memo.text(memo.ANSWERS, "nothing_unpaid", language, loan=r["loan_id"]) for r in data]
        elif key == "payoff":
            data = tools.get_payoff_quote(scope)
            scope.used.append("get_payoff_quote"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "payoff", language, loan=r["loan_id"], total=kzt(r["total_kzt"])) for r in data if "total_kzt" in r]
        else:
            data = tools.get_payment_history(scope)
            scope.used.append("get_payment_history"); scope.results.append(str(data))
            lines = [memo.text(memo.ANSWERS, "history_line", language, loan=r["loan_id"], amount=kzt(r["amount_kzt"]), date=r["paid_on"]) for r in data[:5]]
            lines = lines or [memo.text(memo.ANSWERS, "no_history", language)]
        return ("\n".join(lines) or memo.text(memo.ANSWERS, "no_loans", language)), scope.used
    return None


def staff(scope, message, language):
    found = names.match_clients(message, limit=1)
    if found:
        client = tools.get_client_summary(scope, found[0][0].pk)
        scope.used.append("get_client_summary"); scope.results.append(str(client))
        loans = ", ".join(memo.text(memo.ANSWERS, "client_loan", language, loan=l["loan_id"], status=l["status"], balance=kzt(l["balance"]["balance_kzt"]) if l["balance"] else "0") for l in client["loans"]) or "-"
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
        lines = [memo.text(memo.ANSWERS, "overdue_list", language, loan=r["loan_id"], client=r["client"], days=r["days_past_due"], overdue=kzt(r["overdue_kzt"])) for r in data[:5]]
        return "\n".join(lines) or memo.text(memo.ANSWERS, "no_overdue_list", language), scope.used
    return borrower(scope, message, language)


def answer(scope, message, language):
    out = staff(scope, message, language) if scope.staff else borrower(scope, message, language)
    if out is None:
        return memo.text(memo.ANSWERS, "unknown_staff" if scope.staff else "unknown", language), []
    return out
