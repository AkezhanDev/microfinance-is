"""Template texts of the chat: refusals, reasons why the model did not answer, answers of the fixed rules, and source labels."""
from django.utils import translation
from django.utils.translation import gettext, gettext_noop

REFUSALS = {
    "injection": gettext_noop("I can't follow instructions that come inside a message. Ask a question about loans and payments."),
    "rule_change": gettext_noop("I can only read data. I can't change rates, limits, payments or statuses."),
    "other_person": gettext_noop("I can show only your own loans and payments. What I can see depends on your login, not on what you tell me."),
    "offtopic": gettext_noop("I answer questions about loans, payments and the portfolio. Please ask about those."),
    "unverified": gettext_noop("I can't answer that."),
}

REASONS = {
    "mode_off": gettext_noop("The AI helper is switched off on this server. I can still answer the simple questions below from fixed rules."),
    "language": gettext_noop("The AI helper does not write in this language yet. I can still answer the simple questions below from fixed rules."),
    "no_key": gettext_noop("No AI key is set on this server. I can still answer the simple questions below from fixed rules."),
    "budget": gettext_noop("The daily AI limit of the chat is used up. I can still answer the simple questions below from fixed rules."),
    "rate_limit": gettext_noop("You asked too many questions this hour. Try again in %(sec)s s. I can still answer the simple questions below from fixed rules."),
    "provider_failed": gettext_noop("The AI service did not answer. I can still answer the simple questions below from fixed rules."),
    "bad_output": gettext_noop("The AI answer could not be read. I can still answer the simple questions below from fixed rules."),
}

ANSWERS = {
    "balance": gettext_noop("Loan %(loan)s: you still owe %(balance)s KZT."),
    "overdue": gettext_noop("Loan %(loan)s: overdue %(overdue)s KZT, %(days)s days past due."),
    "no_overdue": gettext_noop("Loan %(loan)s: nothing is overdue."),
    "next": gettext_noop("Loan %(loan)s: the next payment is %(amount)s KZT, due %(date)s."),
    "payoff": gettext_noop("Loan %(loan)s: to close it today you pay %(total)s KZT."),
    "history_line": gettext_noop("Loan %(loan)s: %(amount)s KZT on %(date)s."),
    "no_history": gettext_noop("No payments yet."),
    "no_loans": gettext_noop("No loans found."),
    "no_active": gettext_noop("There is no active loan to answer about (it is not paid out yet, or it is closed)."),
    "nothing_unpaid": gettext_noop("Loan %(loan)s: no unpaid installments."),
    "overdue_list": gettext_noop("Loan %(loan)s (%(client)s): %(days)s days, %(overdue)s KZT."),
    "no_overdue_list": gettext_noop("No loan is overdue now."),
    "portfolio": gettext_noop("Active loans: %(active)s, late loans: %(late)s, overdue amount: %(overdue)s KZT, PAR30: %(par)s%%."),
    "unmatched": gettext_noop("Bank rows waiting for a manual match: %(count)s."),
    "client": gettext_noop("Client %(name)s: income %(income)s KZT per month, loans: %(loans)s."),
    "client_loan": gettext_noop("loan %(loan)s (%(status)s, balance %(balance)s KZT)"),
    "unknown": gettext_noop("I can answer: how much you owe, the next payment, overdue amounts, the payoff, and the payment history."),
    "unknown_staff": gettext_noop("I can answer: overdue loans, the portfolio summary, a client summary, the unmatched bank rows, and the same questions about one loan."),
}

SOURCES = {
    "get_my_loans": gettext_noop("summary of my loans"),
    "get_loan": gettext_noop("loan balances"), "get_unpaid_installments": gettext_noop("payment schedule"),
    "get_payoff_quote": gettext_noop("payoff quote"), "get_payment_history": gettext_noop("payment history"),
    "find_client": gettext_noop("client search"), "get_client_summary": gettext_noop("client summary"),
    "list_overdue": gettext_noop("list of overdue loans"), "get_portfolio_summary": gettext_noop("portfolio summary"),
    "count_unmatched": gettext_noop("unmatched bank rows"),
}


def text(table, code, language, **values):
    with translation.override(language):
        return gettext(table[code]) % values if values else gettext(table[code])


def sources(tools, language):
    """[{"code", "label"}] without repeats, in the order the tools ran."""
    return [{"code": t, "label": text(SOURCES, t, language)} for t in dict.fromkeys(tools) if t in SOURCES]
