"""The card of one suggestion: verdict, headline, preview, steps, checks, model notes, source.

Everything here is built by code from the stored run, the codes of the rules and read-only facts. The model writes
only `model_notes`, and they are labelled as not verified. Nothing here writes to the database.
"""
from django.utils import translation
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop

from . import memo, view_facts, view_steps

VERDICTS = ("ready", "check", "human", "blocked")
MAX_MODEL_NOTES = 3

# Why only the rules were used (or why the model answer was changed). Shown under the card.
SOURCE_REASONS = {
    "mode_off": gettext_noop("AI is switched off, so only fixed rules were used"),
    "language": gettext_noop("AI is not used for this language, so only fixed rules were used"),
    "no_key": gettext_noop("No AI key is set, so only fixed rules were used"),
    "budget": gettext_noop("Daily AI budget used up"),
    "provider_failed": gettext_noop("AI service did not answer"),
    "bad_output": gettext_noop("AI answer was rejected by the checks"),
    "unverified_text": gettext_noop("AI answer was changed by the checks: a detail that could not be verified was removed"),
    "run_cap": gettext_noop("The AI reached its step limit for this row"),
    "injection": gettext_noop("Text looks like an instruction, so only fixed rules were used"),
}


def codes_of(result):
    """Every reason code of a suggestion: the rules' codes and the notes of the checks."""
    rules = result.get("rules") or {}
    return list(dict.fromkeys([*(rules.get("codes") or []), *(rules.get("notes") or []), *(result.get("codes") or [])]))


def verdict_of(result, fallback_reason=""):
    """ready | check | human | blocked. Cheap: no database access."""
    if fallback_reason == "injection" or "injection_suspected" in codes_of(result):
        return "blocked"
    if result.get("action") != "post_to_loan" or result.get("loan_id") is None:
        return "human"
    return "ready" if result.get("confidence") == "high" else "check"


def headline(verdict, loan_id, codes, facts, show_names):
    c, loans = set(codes), ", ".join(map(str, facts.text_ids))
    mine = {"loan": loan_id}
    if verdict == "blocked":
        return _("Guard stopped this row: the payment text looks like an instruction, it was not executed.")
    if verdict in ("ready", "check"):
        if show_names and facts.client_name:
            return _("I suggest posting to loan %(loan)s (%(client)s).") % {**mine, "client": facts.client_name}
        return _("I suggest posting to loan %(loan)s.") % mine
    if {"possible_duplicate", "similar_payment"} & c:
        return _("A person must decide: possible duplicate of an earlier payment.")
    if "many_loan_numbers" in c:
        return _("A person must decide: the text names several loans (%(loans)s).") % {"loans": loans}
    if "conflict" in c:
        return _("A person must decide: the loan number and the name in the text point to different clients.")
    if "no_amount" in c:
        return _("A person must decide: the amount or the date of the row cannot be read.")
    if "future_date" in c:
        return _("A person must decide: the payment date is in the future.")
    if "over_balance" in c:
        return _("A person must decide: the amount is above the balance of loan %(loan)s.") % mine
    if "loan_closed" in c:
        return _("A person must decide: loan %(loan)s is closed or rejected and cannot take a payment.") % mine
    if "loan_not_active" in c:
        return _("A person must decide: loan %(loan)s is not active yet and cannot take a payment.") % mine
    if "many_candidates" in c and facts.active_ids:
        return _("A person must decide: the client has several active loans (%(loans)s).") % {"loans": ", ".join(map(str, facts.active_ids))}
    if "many_candidates" in c:
        return _("A person must decide: several clients or loans fit this text.")
    if "no_active_loan" in c:
        return _("A person must decide: the client has no active loan.")
    if "amount_not_installment" in c:
        return _("A person must decide: the amount does not equal the next installment of loan %(loan)s.") % mine
    if {"not_confirmed", "disagree"} & c:
        return _("A person must decide: the checks did not confirm the choice of the AI model.")
    if "no_candidate" in c:
        if facts.blank_text or not (facts.row.description or "").strip():
            return _("Nothing to match: the text has no client name and no loan number.")
        return _("A person must decide: no client or loan matches this text.")
    return _("A person must decide: this row needs a look.")


def preview(verdict, loan_id, facts, show_names):
    """What "Apply" will do. Only a ready or check suggestion posts anything."""
    if verdict not in ("ready", "check"):
        return {"posts": False, "amount": None, "currency": "KZT", "loan_id": None, "client": None,
                "text": _("Nothing will be posted. Enter a loan number and press Post, or Ignore.")}
    amount, client = view_facts.money(facts.row.amount_kzt), (facts.client_name if show_names and facts.client_name else None)
    values = {"amount": amount, "loan": loan_id, "client": client}
    text = (_("Apply will post %(amount)s KZT to loan %(loan)s (%(client)s). Nothing is posted until you press Apply.") if client
            else _("Apply will post %(amount)s KZT to loan %(loan)s. Nothing is posted until you press Apply.")) % values
    return {"posts": True, "amount": str(facts.row.amount_kzt), "currency": "KZT", "loan_id": loan_id, "client": client, "text": text}


def source_of(run):
    reason = run.fallback_reason
    live = run.mode == "live"
    return {"kind": "ai" if live else "rules", "label": _("Rules + AI model") if live else _("Rules only"),
            "reason_code": reason, "reason_text": _(SOURCE_REASONS[reason]) if reason in SOURCE_REASONS else ""}


def model_notes(run, result):
    """Remarks written by the model: its reasons and risks that are not one of our own template texts. Not verified."""
    if run.mode != "live":
        return []
    own = {memo.one(code, result.get("loan_id"), run.language) for code in (*memo.REASONS, *memo.RISKS)}
    texts = [t for t in [*(result.get("risks") or []), *(result.get("reasons") or [])] if isinstance(t, str) and t not in own]
    return list(dict.fromkeys(texts))[:MAX_MODEL_NOTES]


def rules_only_of(run, result):
    """What the rules alone said (no model): verdict, loan, Apply or not. None for an old run that did not save the rules' loan.

    A template run is its own rules-only answer. For a model run the rules' answer is saved with the run (rules.loan_id).
    """
    rules = result.get("rules") or {}
    if run.mode != "live":
        same = {"action": result.get("action"), "loan_id": result.get("loan_id"), "confidence": result.get("confidence"), "rules": rules}
    elif "loan_id" in rules:
        same = {"action": rules.get("action"), "loan_id": rules.get("loan_id"), "confidence": rules.get("confidence"), "rules": rules}
    else:
        return None
    verdict = verdict_of(same, run.fallback_reason)
    return {"verdict": verdict, "loan_id": same["loan_id"], "can_apply": verdict in ("ready", "check") and same["loan_id"] is not None}


def ai_effect(run, final_verdict, final_loan, rules_only):
    """"none" (the model did not write), "helped" (its checked answer differs from rules only) or "confirmed" (the same)."""
    if run.mode != "live" or rules_only is None:
        return "none"
    # The loan only matters when Apply is offered: "a person decides" with another loan number on the side is the same answer.
    applies = final_verdict in ("ready", "check") and final_loan is not None
    same = rules_only["verdict"] == final_verdict and (not applies or rules_only["loan_id"] == final_loan)
    return "confirmed" if same else "helped"


def build(run, language, show_names=True, today=None):
    """The `view` object of a saved run. `show_names` is False for the collector (no client names, as everywhere else)."""
    result, loan_id = run.result, run.result.get("loan_id")
    codes = codes_of(result)
    verdict = verdict_of(result, run.fallback_reason)
    with translation.override(language):
        facts = view_facts.gather(run.unmatched, loan_id, codes, today)
        source = source_of(run)
        only = rules_only_of(run, result)
        return {
            "rules_only": only, "ai_effect": ai_effect(run, verdict, loan_id, only),
            "verdict": verdict, "can_apply": verdict in ("ready", "check") and loan_id is not None,
            "headline": headline(verdict, loan_id, codes, facts, show_names),
            "preview": preview(verdict, loan_id, facts, show_names),
            "steps": view_steps.build_steps(run, codes, facts, show_names, source["reason_text"]),
            "checks": view_steps.build_checks(codes, facts),
            "model_notes": model_notes(run, result), "source": source,
        }
