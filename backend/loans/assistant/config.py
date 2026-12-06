"""Settings of the chat: its own limits and daily budget, so it cannot eat the budget of the reconciliation helper.

The chat calls the same providers and models as the reconciliation helper (see default_chain below).
The counters live in the Django cache (the same place as the login limit), not in a business table.
"""
import os
import time
from datetime import datetime, timezone

from django.core.cache import cache

from ..reconcile import config as base
from ..reconcile import providers

mode, live_languages, key, timeout_seconds, total_deadline_seconds = (
    base.mode, base.live_languages, base.key, base.timeout_seconds, base.total_deadline_seconds)


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def calls_per_hour():
    return _int("AI_CHAT_CALLS_PER_HOUR", 15)


def daily_token_budget():
    return _int("AI_CHAT_DAILY_TOKEN_BUDGET", 200_000)  # the daily limit of the free Groq plan (~110 questions)


def max_steps():
    return min(_int("AI_CHAT_MAX_STEPS", 3), 3)  # at most 3 model calls: two rounds of tools and the answer


def max_output_tokens():
    return _int("AI_CHAT_MAX_OUTPUT_TOKENS", 1500)  # a reasoning model counts its thinking here too: room for it


def default_chain():
    """The SAME providers, models and request format as the reconciliation helper (it works on the server with Groq).

    AI_CHAT_MODEL_GROQ / AI_CHAT_MODEL_MISTRAL are optional: when they are not set, the chat uses AI_MODEL_GROQ / AI_MODEL_MISTRAL
    (default openai/gpt-oss-120b and mistral-small-latest), so it needs no extra setting on Render.
    """
    chain = providers.default_chain()
    for provider, name in ((chain.providers_all[0], "AI_CHAT_MODEL_GROQ"), (chain.providers_all[1], "AI_CHAT_MODEL_MISTRAL")):
        if os.environ.get(name, "").strip():
            provider.model = os.environ[name].strip()
    return chain


def wait_for_rate(user_id):
    """0 when the person may use the model now (and the call is counted), else the seconds to wait."""
    now, name = time.time(), f"chat:calls:{user_id}"
    data = cache.get(name)
    if data is None or now - data["start"] >= 3600:
        data = {"start": now, "n": 0}
    if data["n"] >= calls_per_hour():
        return int(data["start"] + 3600 - now) + 1
    data["n"] += 1
    cache.set(name, data, 3600)
    return 0


def _today():
    return f"chat:tokens:{datetime.now(timezone.utc):%Y%m%d}"


def tokens_used_today():
    return cache.get(_today(), 0)


def add_tokens(count):
    cache.set(_today(), tokens_used_today() + count, 90_000)
