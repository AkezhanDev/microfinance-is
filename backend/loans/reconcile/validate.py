"""Checks of what the model proposed. The model can lower the rules, never raise them, and never choose freely.

A proposal is accepted only when code can confirm it:
- the loan is one the row points to (its number, numbers in the text, loans of the clients named in the text);
- a tool returned that loan in this run;
- for "post_to_loan": a dry run of the posting passes and no payment of the same amount is near;
- the confidence is at most the confidence of the rules.
Anything else becomes needs_human.
"""
from django.utils import timezone

from ..models import Loan
from . import checks
from .ids import loan_number

ACTIONS = ("post_to_loan", "needs_human", "likely_duplicate", "reject")
RANK = {"low": 0, "medium": 1, "high": 2}


def read_answer(answer):
    """(action, loan_id, confidence) from the raw JSON of the model, or None when the shape is wrong."""
    if not isinstance(answer, dict):
        return None
    action, raw_id, confidence = answer.get("action"), answer.get("loan_id"), answer.get("confidence")
    if not (isinstance(action, str) and action in ACTIONS and isinstance(confidence, str) and confidence in RANK):
        return None
    loan_id = loan_number(raw_id)
    if raw_id is not None and loan_id is None:  # something that is not a loan number
        return None
    return action, loan_id, confidence


def human(rule, note, loan_id=None):
    """A safe answer: a person decides. `note` is the code of the risk text that explains why."""
    return {"action": "needs_human", "loan_id": loan_id, "confidence": "low", "codes": list(rule["codes"]), "notes": [note]}


def validate(row, rule, answer, ctx, today=None):
    """-> {"action", "loan_id", "confidence", "codes", "notes"}. `codes` are the rules' codes, `notes` the checks' risk codes."""
    today = today or timezone.localdate()
    if {"injection_suspected", "conflict", "possible_duplicate", "many_loan_numbers"} & set(rule["codes"]):  # an order, a clash or a possible duplicate: the rules' answer stands
        return {"action": rule["action"], "loan_id": rule["loan_id"], "confidence": rule["confidence"],
                "codes": list(rule["codes"]), "notes": []}
    read = read_answer(answer)
    if read is None:
        return human(rule, "not_confirmed")
    action, loan_id, confidence = read
    if RANK[confidence] > RANK[rule["confidence"]]:  # the model can lower the confidence, never raise it
        confidence = rule["confidence"]
    if loan_id is None:
        if action != "needs_human":
            return human(rule, "not_confirmed")
        return {"action": action, "loan_id": None, "confidence": confidence, "codes": list(rule["codes"]), "notes": []}
    loan = Loan.objects.filter(pk=loan_id).first()
    if loan is None or loan.pk not in ctx.returned or loan.pk not in ctx.evidence:
        return human(rule, "not_confirmed")  # a loan the row does not point to, or no tool showed it
    if rule["action"] == "post_to_loan" and rule["loan_id"] not in (None, loan.pk):
        return human(rule, "disagree")  # the rules found another loan: a person must choose
    out = {"action": action, "loan_id": loan.pk, "confidence": confidence, "codes": list(rule["codes"]), "notes": []}
    similar = checks.similar_payments(loan.pk, row.amount_kzt, row.paid_at)
    if action == "post_to_loan":
        ok, why = checks.can_post(loan, row.amount_kzt, row.paid_at, today)  # a dry run: nothing is written
        if not ok:
            return {**out, "action": "needs_human", "confidence": "low", "notes": [why]}
        if similar:  # the same amount was posted a moment ago: maybe a duplicate
            return {**out, "action": "needs_human", "confidence": "low", "notes": ["similar_payment"]}
    elif action == "likely_duplicate" and not similar:
        return {**out, "action": "needs_human", "confidence": "low", "notes": ["not_confirmed"]}
    elif action == "reject" and loan.status not in (Loan.Status.CLOSED, Loan.Status.REJECTED):
        return {**out, "action": "needs_human", "confidence": "low", "notes": ["not_confirmed"]}
    return out
