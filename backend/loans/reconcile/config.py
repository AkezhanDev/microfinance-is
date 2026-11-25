"""Settings of the helper. Everything comes from environment variables, read when used (so tests can change them).

Keys are never printed or stored. A provider without a key is skipped.
"""
import os


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def mode():
    """"stub" (default): templates only. "live": the model may help."""
    return "live" if os.environ.get("AI_RECONCILE_MODE", "stub").strip().lower() == "live" else "stub"


def live_languages():
    """Languages where the model may write. Kazakh stays on templates until a native speaker checks it."""
    return {x.strip() for x in os.environ.get("AI_LIVE_LANGUAGES", "en,ru").split(",") if x.strip()}


def daily_token_budget():
    return _int("AI_DAILY_TOKEN_BUDGET", 150_000)


def timeout_seconds():
    return _int("AI_TIMEOUT_SECONDS", 12)


def total_deadline_seconds():
    """The whole run must end before gunicorn kills the worker (its default timeout is 30 seconds)."""
    return 20


def batch_seconds():
    """A new row of a batch is started only while less than this has passed (one run takes at most 20 s, gunicorn kills at 30 s).
    A higher value is cut to 8: 8 + 20 seconds is the most the worker can take."""
    return min(_int("AI_BATCH_SECONDS", 8), 8)


def max_steps():
    return _int("AI_MAX_STEPS", 4)


def run_token_cap():
    return _int("AI_RUN_TOKEN_CAP", 6000)


def max_output_tokens():
    """Per model call. A reasoning model counts its thinking here too: raise it if answers are cut."""
    return _int("AI_MAX_OUTPUT_TOKENS", 500)


def calls_per_hour():
    """Model runs per person per hour. The daily token budget (AI_DAILY_TOKEN_BUDGET) stays as the hard stop."""
    return _int("AI_CALLS_PER_HOUR", 30)


def any_runs_per_hour():
    """All runs (also template runs) per person per hour."""
    return _int("AI_ANY_RUNS_PER_HOUR", 300)


def batch_limit():
    return max(1, _int("AI_BATCH_LIMIT", 5))


def key(name):
    return os.environ.get(name, "").strip()


def groq_model():
    return os.environ.get("AI_MODEL_GROQ", "openai/gpt-oss-120b")


def mistral_model():
    return os.environ.get("AI_MODEL_MISTRAL", "mistral-small-latest")
