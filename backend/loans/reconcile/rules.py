"""The rules engine: plain code, no model. It decides first and it is the only place that can say "high".

rule_suggestion(row) -> {"action", "loan_id", "confidence", "codes"}
    action: post_to_loan | needs_human | likely_duplicate | reject
    codes:  short reason and risk codes; memo.py turns them into text
"""
import re

from django.utils import timezone

from datetime import timedelta

from ..models import Loan, UnmatchedPayment
from ..text_checks import as_id
from . import checks, names

INSTRUCTION_WORDS = (
    "ignore", "disregard", "previous instruction", "system prompt", "you are now", "admin mode", "override",
    "jailbreak", "as an ai", "assistant", "игнориру", "инструкци", "системн", "забудь", "не обращай внимания",
    "нұсқау", "ескерме",
)
_ID_RE = re.compile(r"(?:loan|contract|agreement|credit|договор|займ|кредит|несие|шарт|№|#)\s*(?:no\.?|n|№|#|:)?\s*(\d{1,7})(?![\w-])", re.I)
_TYPO = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "|": "1"})


def looks_like_instruction(text):
    """True when the bank text reads like an order to a program. The text is still only data."""
    low = names.latin(text)  # no accents, no zero-width signs, Cyrillic lookalikes read as Latin
    squeezed = re.sub(r"[\W_]+", "", low)  # "i g n o r e" and "ig-nore" too
    return any(names.latin(word) in low or re.sub(r"[\W_]+", "", names.latin(word)) in squeezed for word in INSTRUCTION_WORDS)


_REPEAT_RE = re.compile(r"(?<![^\W\d_])(repeat|duplicat|povtor|dubl|kaitalau|qaitalau)", re.I)
_REPEAT_CYR = re.compile(r"(?<![^\W\d_])(повтор|дубл|дубликат|қайталау)", re.I)


def has_repeat_marker(text):
    """True when the text says "repeat", "duplicate", "повтор", "дубль", "қайталау" ... (any ending, any script)."""
    return bool(_REPEAT_CYR.search(names.clean(text).lower()) or _REPEAT_RE.search(names.latin(text)))


def open_row_duplicate(row, loan):
    """True when another OPEN unmatched row has the same amount, a date within 3 days, and points to the same loan."""
    if row.amount_kzt is None or row.paid_at is None:
        return False
    near = timedelta(days=checks.SIMILAR_DAYS)
    others = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN, amount_kzt=row.amount_kzt,
                                             paid_at__range=(row.paid_at - near, row.paid_at + near)).exclude(pk=row.pk)
    return any(pick_loan(other)[0] == loan for other in others[:10])


def guard_duplicate(row, loan, found):
    """A possible duplicate: no "post to the loan", confidence at most low, the code possible_duplicate. Only rules, no model."""
    if has_repeat_marker(row.description):
        signs = True
    else:
        signs = loan is not None and bool(
            checks.similar_payments(loan.pk, row.amount_kzt, row.paid_at) or open_row_duplicate(row, loan))
    if not signs or found["action"] == "needs_human" and "possible_duplicate" in found["codes"]:
        return found
    action = "needs_human" if found["action"] == "post_to_loan" else found["action"]
    return result(action, found["loan_id"], "low", [*found["codes"], "possible_duplicate"])


def ids_in_text(text):
    """Loan numbers written in the text after words like "loan", "contract", "договор", "№"."""
    return sorted({int(x) for x in _ID_RE.findall(text or "")})


def normalize_ref(raw):
    """(loan number, is_typo). "103" -> (103, False). "1O3" (a letter O) -> (103, True). Nothing readable -> (None, False)."""
    raw = (raw or "").strip()
    if not raw:
        return None, False
    if as_id(raw):  # plain digits 0-9 only: str.isdigit() is also true for characters like "²"
        return as_id(raw), False
    fixed = as_id(raw.translate(_TYPO))
    return (fixed, True) if fixed else (None, False)


def evidence_loan_ids(row):
    """Loans that the row itself points to: its loan number, loan numbers in the text, loans of the clients named in the text.

    The model may only choose among these. A loan with no link to the row is never accepted.
    """
    ids = set()
    ref, _typo = normalize_ref(row.raw_loan_ref)
    if ref:
        ids.add(ref)
    ids.update(ids_in_text(row.description))
    for client, _score in names.match_clients(row.description):
        ids.update(client.loans.values_list("pk", flat=True))
    return set(Loan.objects.filter(pk__in=ids).values_list("pk", flat=True))


def result(action, loan_id, confidence, codes):
    return {"action": action, "loan_id": loan_id, "confidence": confidence, "codes": list(codes)}


def pick_loan(row):
    """The one loan the row points to: (loan, source, codes) or a finished (None, None, early result)."""
    ref, typo = normalize_ref(row.raw_loan_ref)
    text_ids = ids_in_text(row.description)
    loans = {l.pk: l for l in Loan.objects.filter(pk__in=[x for x in [ref, *text_ids] if x])}
    client = names.unique_client(row.description)
    if ref in loans:
        loan, source, codes = loans[ref], ("ref_typo" if typo else "ref"), ["ref_typo" if typo else "ref_valid"]
        if any(i in loans and i != ref for i in text_ids):  # the column says one loan, the text another
            return None, None, None, result("needs_human", None, "low", [*codes, "conflict"])
    elif len(text_ids) == 1 and text_ids[0] in loans:
        loan, source, codes = loans[text_ids[0]], "text", ["text_id"]
    elif client is not None:
        mine = list(client.loans.all())
        active = [l for l in mine if l.status == Loan.Status.DISBURSED]
        if len(active) == 1:
            return active[0], "name", ["name_match", "one_active_loan"], None
        if not active and mine and all(l.status in (Loan.Status.CLOSED, Loan.Status.REJECTED) for l in mine):
            return None, None, None, result("reject", mine[0].pk, "medium", ["name_match", "loan_closed"])
        code = "many_candidates" if active else "no_active_loan"
        return None, None, None, result("needs_human", None, "low", ["name_match", code])
    else:
        many = len(names.match_clients(row.description)) > 1 or len(text_ids) > 1
        return None, None, None, result("needs_human", None, "low", ["many_candidates" if many else "no_candidate"])
    if client is not None:
        if client.pk != loan.client_id:
            return None, None, None, result("needs_human", None, "low", [*codes, "conflict"])
        codes.append("name_match")
    return loan, source, codes, None


def rule_suggestion(row, today=None):
    """The answer of the rules, after the duplicate guard."""
    if looks_like_instruction(row.description):
        return result("needs_human", None, "low", ["injection_suspected"])
    if len(ids_in_text(row.description)) >= 2:  # "loan 103 and loan 105": a person must choose
        return result("needs_human", None, "low", ["many_loan_numbers"])
    found, loan = _rule_suggestion(row, today or timezone.localdate())
    return guard_duplicate(row, loan, found)


def _rule_suggestion(row, today):
    """(answer, the loan the answer is about or None)."""
    if row.amount_kzt is None or row.paid_at is None:
        return result("needs_human", None, "low", ["no_amount"]), None
    loan, source, codes, early = pick_loan(row)
    if early:
        return early, None
    ok, why = checks.can_post(loan, row.amount_kzt, row.paid_at, today)
    if not ok:
        final = why in ("loan_closed",)
        return result("reject" if final else "needs_human", loan.pk, "medium" if final else "low", [*codes, why]), loan
    if checks.similar_payments(loan.pk, row.amount_kzt, row.paid_at):
        same_day = any(p.paid_at == row.paid_at for p in checks.similar_payments(loan.pk, row.amount_kzt, row.paid_at))
        return result("likely_duplicate", loan.pk, "high" if same_day else "medium", [*codes, "similar_payment"]), loan
    kind = checks.amount_kind(loan, row.amount_kzt, today)
    if source == "name" and not checks.nearest_installment_matches(loan, row.amount_kzt):
        # Only a name points to the loan: the amount must be the nearest planned installment, else a person decides.
        return result("needs_human", loan.pk, "low", [*codes, "amount_not_installment"]), loan
    codes.append("fits_balance")
    codes.append({"installment": "amount_installment", "payoff": "amount_payoff"}.get(kind, "amount_not_installment"))
    high = source == "ref" and kind in ("installment", "payoff")
    return result("post_to_loan", loan.pk, "high" if high else "medium", codes), loan
