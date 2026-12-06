"""Template texts of the loan review: the checks of the rules, the formula line, and the reasons why the model did not write.

The code of a text stays the same in every language. Names, phones and balances of other clients are never written here.
"""
from decimal import Decimal

from django.utils import translation
from django.utils.translation import gettext, gettext_noop

CHECKS = {
    "no_income": gettext_noop("No monthly income is recorded for this client."),
    "ratio_risk": gettext_noop("The monthly payment is %(pct)s%% of the income. Above 50%% is high risk."),
    "ratio_check": gettext_noop("The monthly payment is %(pct)s%% of the income. Above 35%% needs a check."),
    "income_odd": gettext_noop("The recorded income (%(income)s KZT per month) is unusually high. Check the documents."),
    "far_late": gettext_noop("A loan of this client is %(days)s days past due."),
    "late_many": gettext_noop("This client has %(count)s overdue installments now."),
    "late_some": gettext_noop("Overdue installments now: %(count)s."),
    "late_history": gettext_noop("Installments paid late in the past: %(count)s."),
    "score_low": gettext_noop("The score is %(score)s of 100 (high risk band)."),
    "active_many": gettext_noop("The client already has %(count)s active loans."),
    "amount_jump": gettext_noop("The amount is more than 3 times the biggest earlier loan (%(biggest)s KZT)."),
    "outside_product": gettext_noop("The amount or the term is outside the limits of the product."),
    "repeat_application": gettext_noop("The client has another application waiting: loan %(other)s."),
    "recent_reject": gettext_noop("An application of this client was rejected in the last 90 days: loan %(other)s."),
    "text_suspicious": gettext_noop("A name, a city or a comment in this file looks like an instruction. It was read as plain text only."),
    "all_clear": gettext_noop("No rule found a problem."),
}

REASONS = {
    "mode_off": gettext_noop("The AI helper is switched off on this server. Only the formulas are shown."),
    "language": gettext_noop("The AI helper does not write in this language yet. Only the formulas are shown."),
    "no_key": gettext_noop("No AI key is set on this server. Only the formulas are shown."),
    "budget": gettext_noop("The daily AI limit is used up. Only the formulas are shown."),
    "rate_limit": gettext_noop("Too many AI reviews this hour. Try again in %(sec)s s. Only the formulas are shown."),
    "injection": gettext_noop("A name, a city or a comment in this file looks like an instruction, so the AI was not asked."),
    "provider_failed": gettext_noop("The AI service did not answer. Only the formulas are shown."),
    "bad_output": gettext_noop("The AI answer could not be read. Only the formulas are shown."),
}

FORMULA = gettext_noop("Payment %(pay)s KZT / income %(inc)s KZT = %(pct)s%%")
NO_INCOME_FORMULA = gettext_noop("Payment %(pay)s KZT / income: not recorded")
REMOVED = gettext_noop("Some text written by the AI was removed: the system could not verify it.")


def check_text(code, params, language):
    with translation.override(language):
        return gettext(CHECKS[code]) % {k: v for k, v in params.items()}


def reason_text(code, language, **params):
    with translation.override(language):
        return gettext(REASONS[code]) % params


def formula_line(fit, language):
    # like the pages: 97 145, not 97,145 (Decimal, never float)
    pay, inc = (f"{Decimal(str(fit[k])):,.0f}".replace(",", " ") for k in ("payment_kzt", "income_kzt"))
    with translation.override(language):
        if fit["payment_to_income_percent"] is None:
            return gettext(NO_INCOME_FORMULA) % {"pay": pay}
        return gettext(FORMULA) % {"pay": pay, "inc": inc, "pct": fit["payment_to_income_percent"]}


def removed_text(language):
    with translation.override(language):
        return gettext(REMOVED)
