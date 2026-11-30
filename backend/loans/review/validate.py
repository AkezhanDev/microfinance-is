"""Checks of what the model wrote. Everything the model calls a fact is compared with the data of the tools.

- numbers (amounts, dates, loan numbers) must occur in the data the tools returned; a text with another number is removed;
- sizes written in words ("over a million") are removed;
- a text about sex, age, nationality or religion is removed (those fields are never sent, and never used);
- a flag must name a field from FIELDS;
- the verdict can only get worse, and only when at least one flag survived the checks.
"""
import re

from ..reconcile import numbers
from . import rules

FIELDS = ("income", "amount", "term", "payment_to_income", "late_payments", "loan_history", "active_loans", "product_limits",
          "repeat_application", "score")
MAX_FLAGS, MAX_QUESTIONS, MAX_SENTENCES, MAX_CHARS = 3, 3, 3, 400

# Topics the decision must never use. A text that touches them is dropped, in the three languages of the project.
FORBIDDEN = re.compile(
    r"\b(age|aged|gender|sex|male|female|man|woman|men|women|nationality|national origin|ethnic\w*|race|racial|religio\w*|muslim|christian|"
    r"пол|возраст\w*|национальн\w*|этнич\w*|религи\w*|мужчин\w*|женщин\w*|мусульман\w*|христиан\w*|"
    r"жас\w*|жыныс\w*|ұлт\w*|дін\w*)\b", re.I)


def one_line(value, limit=MAX_CHARS):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(ch for ch in value if ch.isprintable()).split())[:limit]


def sentences(text):
    parts = [p for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    return " ".join(parts[:MAX_SENTENCES])


def allowed_numbers(case):
    found = set()
    for text in case.texts():
        found |= numbers.numbers_in(text)
    return found


def text_ok(text, allowed):
    return bool(text) and numbers.numbers_in(text) <= allowed and not numbers.NUMBER_WORDS.search(text) and not FORBIDDEN.search(text)


def read_answer(answer):
    return answer if isinstance(answer, dict) else None


def clean(answer, case, base):
    """-> {"summary", "flags", "questions", "verdict", "removed"}. `removed` counts the texts that failed a check."""
    allowed = allowed_numbers(case)
    removed = 0
    summary = sentences(one_line(answer.get("summary"), 700))
    if summary and not text_ok(summary, allowed):
        summary, removed = "", removed + 1
    flags = []
    raw_flags = answer.get("flags") if isinstance(answer.get("flags"), list) else []
    for item in raw_flags[:MAX_FLAGS + 2]:
        if not isinstance(item, dict):
            continue
        field, text = item.get("field"), one_line(item.get("text"), 200)
        if field not in FIELDS or not text_ok(text, allowed):
            removed += 1
            continue
        flags.append({"field": field, "text": text})
    questions = []
    raw_questions = answer.get("questions_for_client") if isinstance(answer.get("questions_for_client"), list) else []
    for item in raw_questions[:MAX_QUESTIONS + 2]:
        text = one_line(item, 200)
        if not text:
            continue
        if text_ok(text, allowed):
            questions.append(text)
        else:
            removed += 1
    verdict = rules.lower(base, answer.get("verdict")) if flags else base  # a worse verdict needs a flag that passed the checks
    return {"summary": summary, "flags": flags[:MAX_FLAGS], "questions": questions[:MAX_QUESTIONS], "verdict": verdict, "removed": removed}
