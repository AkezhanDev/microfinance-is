"""Checks of the text that the model writes: no invented numbers, no client names.

Every number in a reason or a risk must occur in the bank row, in the arguments of a tool call or in a
tool result of this run. A text that fails is replaced by a template (see memo.py).
"""
import json
import re

from . import names

_GROUP = re.compile(r"(?<=\d)[   ](?=\d{3}(?!\d))")  # "47 279.80" -> "47279.80"
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def normalize(token):
    """One number as a plain string: "47,279.80" and "47 279.80" -> "47279.8"; "1000.0" -> "1000"; "007" -> "7"."""
    if "," in token and "." in token:  # 47,279.80: the comma groups thousands
        token = token.replace(",", "")
    elif "," in token:
        head, _, tail = token.rpartition(",")
        head = head.replace(",", "")
        token = head + tail if len(tail) == 3 else f"{head}.{tail}"  # 47,279 (thousands) or 47279,80 (decimal comma)
    whole, _, fraction = token.partition(".")
    fraction = fraction.rstrip("0")
    return (whole.lstrip("0") or "0") + (f".{fraction}" if fraction else "")


def numbers_in(text):
    return {normalize(t) for t in _NUMBER.findall(_GROUP.sub("", str(text)))}


def allowed_numbers(row, calls, results):
    """Numbers the model may write: from the row, from the arguments it sent, from the tool results."""
    source = [row.bank_ref, row.raw_loan_ref, row.raw_amount, row.raw_date, row.description,
              row.amount_kzt, row.paid_at]
    source += [json.dumps(c, ensure_ascii=False) for c in calls] + list(results)
    found = set()
    for item in source:
        found |= numbers_in(item)
    return found


def forbidden_names(row, results):
    """Name words that came from the database (tool results) but are not in the bank text."""
    seen = set()
    for text in results:
        for match in re.findall(r'"name":"([^"]+)"', text):
            seen.update(w for w in names.tokens(match) if len(w) > 2)
    return seen - set(names.tokens(row.description))


def check_texts(texts, allowed, banned):
    """(clean texts, number of texts that failed). A failed text becomes None, the caller puts a template there."""
    clean, bad = [], 0
    for text in texts:
        words = set(names.tokens(text))
        if not numbers_in(text) <= allowed or words & banned:
            clean.append(None)
            bad += 1
        else:
            clean.append(text)
    return clean, bad
