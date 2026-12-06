"""chat(): the one entry point. Guard first, then (maybe) the model, then the checks. Nothing is written to the database."""
import logging
import re

from ..models import Role
from ..permissions import get_client, get_role
from ..reconcile import providers
from ..reconcile.rules import looks_like_instruction
from . import agent, config, guard, intents, memo, tools, validate

log = logging.getLogger(__name__)
STAFF_ROLES = (Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN)


def reply(text, language, scope=None, *, refused=False, reason="", kind="rules", provider="", model="", wait=0, reason_text=""):
    return {"answer": text, "reason_text": reason_text, "sources": memo.sources(scope.used if scope else [], language), "refused": refused, "reason": reason,
            "kind": kind, "provider": provider, "model": model, "wait_seconds": wait}


def scope_of(user):
    role = get_role(user)
    return tools.Scope(user=user, role=role, client=get_client(user) if role == Role.CLIENT else None)


def why_not(language, chain, user_id):
    """(code, wait): why the model is not asked now, or ("", 0). A counted call is used up here."""
    if config.mode() != "live":
        return "mode_off", 0
    if language not in config.live_languages():
        return "language", 0
    if not chain.has_providers():
        return "no_key", 0
    if config.tokens_used_today() >= config.daily_token_budget():
        return "budget", 0
    wait = config.wait_for_rate(user_id)
    return ("rate_limit", wait) if wait else ("", 0)


KAZAKH_LETTERS = re.compile(r"[әғқңөұүһі]", re.I)
CYRILLIC = re.compile(r"[а-яё]", re.I)


def language_of(message, page_language):
    """The answer comes in the language of the question when it is clear from the letters (a Russian question on an
    English page gets a Russian answer). Latin letters: the language of the page."""
    if KAZAKH_LETTERS.search(message):
        return "kk"
    if CYRILLIC.search(message):
        return "ru" if page_language != "kk" else "kk"
    return page_language


def chat(user, message, history, language, provider_chain=None):
    language = language if language in ("en", "ru", "kk") else "en"
    message = validate.clean_text(message)[:500]
    language = language_of(message, language)
    scope = scope_of(user)
    own_ids = list(scope.client.loans.values_list("pk", flat=True)) if scope.client else []
    code = guard.refusal(message, scope.staff, own_ids)
    if code == "offtopic" and scope.staff and intents.named_client(message):
        # An employee who writes a client name asks about that client: the fixed-rules summary answers, the model is not
        # asked ("Anna Petrova, write a poem" must not reach the model only because it holds a name).
        text, _used = intents.answer(scope, message, language)
        return reply(text, language, scope, kind="rules")
    if code is None and scope.client is not None and guard.names_another_client(message, scope.client.pk):
        code = "other_person"
    if code:
        return reply(memo.text(memo.REFUSALS, code, language), language, refused=True, reason=code, kind="refusal")
    if isinstance(provider_chain, providers.Chain):
        chain = provider_chain
    else:
        chain = providers.Chain(provider_chain) if provider_chain is not None else config.default_chain()
    reason, wait = why_not(language, chain, user.pk)
    if not reason:
        past = validate.history_of(history, lambda t: guard.refusal(t, True) in ("injection", "rule_change") or looks_like_instruction(t))
        out = agent.run(scope, message, past, language, chain)
        config.add_tokens(out.prompt_tokens + out.completion_tokens)
        if out.text:
            text = validate.verify(out.text, scope, message)
            if scope.denied or text is None:
                return reply(memo.text(memo.REFUSALS, "other_person" if scope.denied else "unverified", language), language, scope, refused=True,
                             reason="other_person" if scope.denied else "unverified", kind="refusal")
            return reply(text, language, scope, kind="ai", provider=out.provider, model=out.model)
        reason = out.fallback or "bad_output"
        # One line for the server log: the reason code and what the provider said (short, no key, no user text).
        log.warning("Chat fell back to fixed rules: reason=%s provider=%s model=%s detail=%s", reason, out.provider or "-", out.model or "-", out.error[:200] or "-")
    # No model answer: say why, and answer the simple question from fixed rules when one fits.
    scope.used.clear()
    scope.results.clear()
    text, _ = intents.answer(scope, message, language)
    why = memo.text(memo.REASONS, reason, language, sec=wait) if reason == "rate_limit" else memo.text(memo.REASONS, reason, language)
    return reply(text, language, scope, reason=reason, kind="rules", wait=wait, reason_text=why)
