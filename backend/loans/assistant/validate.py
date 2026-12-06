"""Checks of the answer text: every number (amount, date, loan number) must occur in the tool results or in the user's own message.
An answer with a number that nothing confirms is replaced, not repaired.
"""
import re

from ..reconcile import numbers

MAX_CHARS = 700


MARKDOWN = re.compile(r"\*\*|__|`")
PLAIN_MONEY = re.compile(r"\b\d{4,}\.\d{2}\b")  # 47279.80 -> 47 279.80 (with cents: never a year or a loan number)
GROUPED = re.compile(r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b")  # 1,730,862.29 (the model) -> 1 730 862.29 (the pages)
ISO_DATE = re.compile(r"\b(\d{4})[-\u2010\u2011](\d{2})[-\u2010\u2011](\d{2})\b")


def clean_text(value):
    """Printable characters only, one space between words, line breaks kept, at most MAX_CHARS.

    Every kind of space (the model writes narrow no-break spaces) becomes a plain space first:
    isprintable() is False for them, so "loan\u202f106" became "loan106".
    """
    def plain(line):
        return "".join(" " if ch.isspace() else ch for ch in line if ch.isspace() or ch.isprintable())
    lines = (" ".join(plain(line).split()) for line in str(value).splitlines())
    return "\n".join(lines).strip()[:MAX_CHARS]


def tidy(text):
    """After the checks: no Markdown stars, money and dates like on the pages (1 730 862.29, 26.01.2027)."""
    text = MARKDOWN.sub("", text)
    text = GROUPED.sub(lambda m: m.group(0).replace(",", " "), text)
    text = PLAIN_MONEY.sub(lambda m: f"{int(m.group(0)[:-3]):,}".replace(",", " ") + m.group(0)[-3:], text)
    return ISO_DATE.sub(lambda m: f"{m.group(3)}.{m.group(2)}.{m.group(1)}", text)


def allowed_numbers(scope, message):
    found = set()
    for text in scope.results:
        found |= numbers.numbers_in(text)
    found |= numbers.numbers_in(message, plain=True)  # a loan number the user wrote himself
    return found


def verify(text, scope, message):
    """The clean text, or None when it holds a number nothing confirmed or a size written in words."""
    text = clean_text(text)
    if not text:
        return None
    if not numbers.numbers_in(text) <= allowed_numbers(scope, message) or numbers.NUMBER_WORDS.search(text):
        return None
    return tidy(text)


def history_of(raw, language_guard):
    """The last 6 messages the browser sent, as plain role/content pairs. Anything that reads like an order is dropped."""
    out = []
    for item in (raw or [])[-6:]:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant") or not isinstance(item.get("content"), str):
            continue
        content = clean_text(item["content"])[:500]
        if content and not language_guard(content):
            out.append({"role": item["role"], "content": content})
    return out
