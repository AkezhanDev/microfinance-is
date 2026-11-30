"""Checks of the answer text: every number (amount, date, loan number) must occur in the tool results or in the user's own message.
An answer with a number that nothing confirms is replaced, not repaired.
"""
import re

from ..reconcile import numbers

MAX_CHARS = 700


def clean_text(value):
    """Printable characters only, one space between words, line breaks kept, at most MAX_CHARS."""
    lines = (" ".join("".join(ch for ch in line if ch.isprintable()).split()) for line in str(value).splitlines())
    return "\n".join(lines).strip()[:MAX_CHARS]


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
    return text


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
