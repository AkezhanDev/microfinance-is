"""suggest(): the one entry point. Rules first, then (maybe) the model, then checks, then save the run.

The service writes ONLY to ai_reconcile_runs and the audit log. It never touches payments,
installments, loans or the unmatched row. A person applies a suggestion with the normal "resolve" action.
"""
import hashlib
import json
import time
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone, translation
from rest_framework.exceptions import PermissionDenied, Throttled
from django.utils.translation import gettext as _

from .. import services
from ..api.permissions import BANK_ROLES
from ..models import AiReconcileRun, UnmatchedPayment
from ..permissions import get_role
from . import agent, config, memo, names, numbers, providers, rules, tools, validate

NO_MODEL = ("mode_off", "language", "no_key", "budget", "injection")  # reasons where the model was not called
STABLE = ("mode_off", "language", "no_key", "injection")  # a template run with such a reason is repeated only when the reason changes


def input_hash(row, rule, language):
    data = [row.bank_ref, row.raw_loan_ref, row.raw_amount, row.raw_date, row.description, str(row.amount_kzt),
            str(row.paid_at), rule, language]
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def tokens_used_today():
    """Tokens of today (UTC) from all runs. A run that failed after some calls still used tokens."""
    start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    total = AiReconcileRun.objects.filter(created_at__gte=start).aggregate(p=Sum("prompt_tokens"), c=Sum("completion_tokens"))
    return (total["p"] or 0) + (total["c"] or 0)


def check_rate(user):
    """10 calls per user per hour. Only runs where the model was tried count: templates cost nothing."""
    since = timezone.now() - timedelta(hours=1)
    tried = AiReconcileRun.objects.filter(created_by=user, created_at__gte=since).exclude(fallback_reason__in=NO_MODEL)
    if tried.count() >= config.calls_per_hour():
        raise Throttled(detail=_("Too many AI suggestions. Try again in a while."))


def check_role(user):
    if get_role(user) not in BANK_ROLES:
        raise PermissionDenied(_("Your role has no access to this page."))


def payload(run, cached=False, language=None):
    """What the API returns for a saved run.

    A template run is written again in the language of the request (the codes are saved with it), so the texts
    follow the language switch. The text of a model run stays in the language it was made in.
    """
    result = dict(run.result)
    if language and language != run.language and run.mode == "stub" and "codes" in result:
        result["reasons"], result["risks"] = memo.render(result["codes"], result["loan_id"], language)
    return {**result, "run_id": run.pk, "created_at": run.created_at.isoformat(), "cached": cached}


def latest(row):
    return AiReconcileRun.objects.filter(unmatched=row).first()


def latest_results(ids, language=None):
    """{unmatched id: payload} for a page of rows, in one query."""
    found = {}
    for run in AiReconcileRun.objects.filter(unmatched_id__in=list(ids)).order_by("unmatched_id", "-created_at", "-run_id"):
        found.setdefault(run.unmatched_id, payload(run, cached=True, language=language))
    return found


def live_ready(language, chain):
    """None when the model may be used, else the fallback reason."""
    if config.mode() != "live":
        return "mode_off"
    if language not in config.live_languages():
        return "language"
    if not chain.has_providers():
        return "no_key"
    if tokens_used_today() >= config.daily_token_budget():
        return "budget"
    return None


def stub_result(rule, language):
    reasons, risks = memo.render(rule["codes"], rule["loan_id"], language)
    return {"action": rule["action"], "loan_id": rule["loan_id"], "confidence": rule["confidence"],
            "reasons": reasons, "risks": risks, "codes": list(rule["codes"])}


def as_texts(value):
    """Up to 4 texts of at most 160 characters from a JSON value (anything else gives an empty list)."""
    return [str(t)[:160] for t in value[:4]] if isinstance(value, list) else []


def live_result(row, rule, language, chain, today):
    """(result, outcome, ctx, fallback). The proposal of the model after the checks, or the rules' answer when it fails."""
    ctx = tools.Context(row)
    try:
        outcome = agent.run(row, language, chain, ctx)
    except Exception as exc:  # the helper is optional: whatever goes wrong, the person still gets the template answer
        outcome = agent.Outcome(fallback="provider_failed", error=f"{type(exc).__name__}: {exc}"[:200], steps=list(ctx.steps))
    if outcome.answer is not None and validate.read_answer(outcome.answer) is None:
        outcome.answer, outcome.fallback, outcome.error = None, "bad_output", "the answer has the wrong shape"
    if outcome.answer is None:
        return stub_result(rule, language), outcome, ctx, outcome.fallback
    see_the_loan(ctx, outcome.answer)
    final = validate.validate(row, rule, outcome.answer, ctx, today)
    reasons, risks = as_texts(outcome.answer.get("reasons")), as_texts(outcome.answer.get("risks"))
    allowed = numbers.allowed_numbers(row, ctx.calls, ctx.results)
    banned = numbers.forbidden_names(row, ctx.results)
    clean, bad = numbers.check_texts(reasons + risks, allowed, banned, keep=names.tokens(row.description))
    clean = [t if t is not None else memo.one("unverified_text", final["loan_id"], language) for t in clean]
    reasons, risks = clean[:len(reasons)], clean[len(reasons):]
    # The warnings of the rules are always shown, before what the model wrote.
    rule_reasons, rule_risks = memo.render(rule["codes"], rule["loan_id"], language)
    notes = [memo.one(code, final["loan_id"], language) for code in final["notes"]]
    risks = list(dict.fromkeys([*rule_risks, *notes, *risks]))
    if not reasons and final["loan_id"] == rule["loan_id"]:  # the model wrote nothing: use the template reasons
        reasons = rule_reasons
    result = {"action": final["action"], "loan_id": final["loan_id"], "confidence": final["confidence"],
              "reasons": reasons[:4], "risks": risks[:4]}
    return result, outcome, ctx, ("unverified_text" if bad else "")


def see_the_loan(ctx, answer):
    """A model that answers at once, without a tool call, still proposed a loan the row points to: the code shows it to itself.

    It is the same read-only tool, recorded in the steps, so "a tool returned this loan" is true. A loan the row does not
    point to is not available to the tool, so it stays unconfirmed.
    """
    loan_id = answer.get("loan_id")
    if isinstance(loan_id, str) and loan_id.strip().isdigit():
        loan_id = int(loan_id)
    if isinstance(loan_id, int) and not isinstance(loan_id, bool) and loan_id in ctx.evidence and loan_id not in ctx.returned:
        tools.run_tool(ctx, "get_loan", {"loan_id": loan_id})


def suggest(user, unmatched_id, language, force=False, provider_chain=None, today=None):
    """One suggestion for one open unmatched row. Returns the payload (a dict)."""
    check_role(user)
    row = UnmatchedPayment.objects.get(pk=unmatched_id)
    if row.status != UnmatchedPayment.Status.OPEN:
        raise services.ServiceError(_("This row is already closed."))
    language = language if language in ("en", "ru", "kk") else "en"
    today = today or timezone.localdate()
    rule = rules.rule_suggestion(row, today)
    digest = input_hash(row, rule, language)
    if isinstance(provider_chain, providers.Chain):
        chain = provider_chain
    else:
        chain = providers.Chain(provider_chain) if provider_chain is not None else providers.default_chain()
    fallback = live_ready(language, chain)  # why the model cannot be used now (None: it can)
    if fallback is None and "injection_suspected" in rule["codes"]:
        fallback = "injection"  # the bank text reads like an order: the model is not asked at all
    previous = AiReconcileRun.objects.filter(unmatched=row, input_hash=digest).first()
    if previous and not force and (previous.mode == "live" or (previous.fallback_reason in STABLE and previous.fallback_reason == fallback)):
        return payload(previous, cached=True, language=language)
    if fallback is None:
        check_rate(user)
    started = time.monotonic()
    outcome = ctx = None
    with translation.override(language):
        if fallback is None:
            result, outcome, ctx, fallback = live_result(row, rule, language, chain, today)
        else:
            result = stub_result(rule, language)
    live = outcome is not None and outcome.answer is not None
    result.update(mode="live" if live else "stub", fallback_reason=fallback or "",
                  provider=outcome.provider if live else "", model=outcome.model if live else "",
                  steps=ctx.steps if ctx else [], rules={"action": rule["action"], "confidence": rule["confidence"]})
    run = AiReconcileRun.objects.create(
        unmatched=row, created_by=user, language=language, input_hash=digest, mode=result["mode"],
        fallback_reason=result["fallback_reason"], provider=result["provider"], model=result["model"],
        prompt_tokens=outcome.prompt_tokens if outcome else 0, completion_tokens=outcome.completion_tokens if outcome else 0,
        latency_ms=int((time.monotonic() - started) * 1000), rule_action=rule["action"], rule_confidence=rule["confidence"],
        action=result["action"], loan_id=result["loan_id"], confidence=result["confidence"], steps=result["steps"],
        result=result, error=(outcome.error if outcome else "")[:200],
    )
    services.audit(user, "payment.ai_suggest", row, f"{result['mode']} {result['action']} loan {result['loan_id']}")
    return payload(run, language=language)
