"""Checks of the text that the model writes: no invented numbers, no client names.

Every number in a reason or a risk must occur in the bank row, in the arguments of a tool call or in a
tool result of this run. A text that fails is replaced by a template (see memo.py).
"""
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


def numbers_in(text, plain=False):
    """The numbers of a text. With plain=True money (a number with a decimal point) is skipped."""
    found = _NUMBER.findall(_GROUP.sub("", str(text)))
    return {normalize(t) for t in found if not (plain and ("." in t or "," in t))}


def allowed_numbers(row, results):
    """Numbers the model may write: from the row and from the tool results. Not from what the model asked for:
    a number in a call proves nothing (the call may have failed)."""
    source = [row.bank_ref, row.raw_loan_ref, row.raw_amount, row.raw_date, row.description,
              row.amount_kzt, row.paid_at]
    found = set()
    for item in source:
        found |= numbers_in(item)
    for text in results:  # from the tools only loan numbers, installment numbers, dates and days: no balances or amounts of other people
        found |= numbers_in(text, plain=True)
    return found


def forbidden_names(row, results):
    """Name words that came from the database (tool results) but are not in the bank text."""
    seen = set()
    for text in results:
        for match in re.findall(r'"name":"([^"]+)"', text):
            seen.update(w for w in names.tokens(match) if len(w) > 2)
    return seen - set(names.tokens(row.description))


def hits_a_name(words, banned, keep):
    """A word is a database name when it is one, or has the same first 5 letters (a case ending: Bekova, Bekovoy)."""
    stems = {b[:5] for b in banned if len(b) >= 5}
    return any(w not in keep and (w in banned or (len(w) >= 5 and w[:5] in stems)) for w in words)


# A size written in words ("over a million", "тысяч") tells the order of a balance without a digit: such a text is removed.
# "сотни" and "сот" (hundreds), but not "сотрудник" (an employee): that word sent every polite Russian answer away.
NUMBER_WORDS = re.compile(r"million|billion|thousand|hundred|миллион|миллиард|тысяч|тыс\b|млн|мың|\bжүз\b|\bсот(?!руд|ов)", re.I)


def check_texts(texts, allowed, banned, keep=()):
    """(clean texts, number of texts that failed). A failed text becomes None, the caller puts a template there.

    `keep` are the words of the bank text itself: the model may repeat them.
    """
    clean, bad = [], 0
    for text in texts:
        words = set(names.tokens(text))
        if not numbers_in(text) <= allowed or NUMBER_WORDS.search(text) or hits_a_name(words, banned, set(keep)):
            clean.append(None)
            bad += 1
        else:
            clean.append(text)
    return clean, bad
