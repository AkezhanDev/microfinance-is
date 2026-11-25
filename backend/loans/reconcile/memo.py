"""Template texts for the suggestion (used in stub mode, and for notes the checks add in live mode).

Each text has a code. The code stays the same in every language: the text is translated with gettext.
Names of clients are never written into these texts (the collector must not learn them from here).
"""
from django.utils import translation
from django.utils.translation import gettext, gettext_noop

REASONS = {
    "ref_valid": gettext_noop("The bank row names loan %(loan)s."),
    "ref_typo": gettext_noop("The loan number in the bank row looks like a typo of loan %(loan)s."),
    "text_id": gettext_noop("The payment text names loan %(loan)s."),
    "name_match": gettext_noop("The name in the payment text matches the client of loan %(loan)s."),
    "one_active_loan": gettext_noop("This client has one active loan: %(loan)s."),
    "fits_balance": gettext_noop("The amount fits the balance of loan %(loan)s."),
    "amount_installment": gettext_noop("The amount equals an unpaid installment of loan %(loan)s."),
    "amount_payoff": gettext_noop("The amount equals the payoff of loan %(loan)s."),
    # name_match when no single loan is known (see render):
    "name_match_no_loan": gettext_noop("The name in the payment text matches a client who has no active loan."),
    "name_match_many": gettext_noop("The name in the payment text matches a client who has several active loans."),
}

RISKS = {
    "amount_not_installment": gettext_noop("The amount does not equal an unpaid installment."),
    "possible_duplicate": gettext_noop("Possible duplicate: a repeat marker or a similar payment or row was found. A person must decide."),
    "many_loan_numbers": gettext_noop("Several loan numbers in the text. A person must choose."),
    "similar_payment": gettext_noop("A payment of the same amount was posted to the loan within 3 days."),
    "over_balance": gettext_noop("The amount is bigger than the balance of loan %(loan)s."),
    "loan_not_active": gettext_noop("Loan %(loan)s is not active yet, so it cannot take a payment now."),
    "loan_closed": gettext_noop("Loan %(loan)s is closed or rejected and cannot take a payment."),
    "many_candidates": gettext_noop("Several clients or loans fit this text. A person must choose."),
    "no_candidate": gettext_noop("No client or loan could be found from this row."),
    "no_active_loan": gettext_noop("The client has no active loan."),
    "conflict": gettext_noop("The loan number and the name in the text point to different clients."),
    "injection_suspected": gettext_noop("The payment text looks like an instruction. It was read as plain text only."),
    "no_amount": gettext_noop("The amount or the date of the row cannot be read."),
    "future_date": gettext_noop("The payment date is in the future."),
    "not_confirmed": gettext_noop("The checks did not confirm the choice of the model. A person must choose."),
    "disagree": gettext_noop("The model and the rules point to different loans. A person must choose."),
    "unverified_text": gettext_noop("A detail written by the model could not be verified and was removed."),
}


def render(codes, loan_id, language):
    """(reasons, risks): the texts of the codes, in the language. Unknown codes are skipped."""
    values = {"loan": loan_id if loan_id is not None else "-"}
    if loan_id is None and "name_match" in codes:  # no loan number to write: say why there is none
        own = "name_match_no_loan" if "no_active_loan" in codes else "name_match_many"
        codes = [own if c == "name_match" else c for c in codes]
    with translation.override(language):
        reasons = [gettext(REASONS[c]) % values for c in codes if c in REASONS]
        risks = [gettext(RISKS[c]) % values for c in codes if c in RISKS]
    return reasons[:4], risks[:4]


def one(code, loan_id, language):
    """The text of one code (reason or risk)."""
    reasons, risks = render([code], loan_id, language)
    return (reasons or risks or [""])[0]
