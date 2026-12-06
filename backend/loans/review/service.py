"""review(): the one entry point. Formulas first, then (maybe) the model, then the checks. Nothing is saved.

The only write is one line in the audit log (code loan.ai_review) when the model was asked: who asked, the mode and the
verdict. No new table. With the AI off nothing is written (a page view is not an action).
"""
import logging
import re
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _

from .. import services
from ..models import AuditLog, Loan
from ..reconcile import config, providers
from ..reconcile.service import tokens_used_today as reconcile_tokens
from . import memo, model, rules, tools, validate

log = logging.getLogger(__name__)
ACTION = "loan.ai_review"
TOKENS = re.compile(r"tok=(\d+)")


def entries(since):
    return AuditLog.objects.filter(action=ACTION, created_at__gte=since)


def tokens_used_today():
    """Tokens of the day: the reconciliation runs plus the reviews (the review writes its tokens in the audit line)."""
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)  # midnight in Almaty, not UTC
    used = sum(int(m.group(1)) for d in entries(start).values_list("detail", flat=True) if (m := TOKENS.search(d)))
    return reconcile_tokens() + used


def wait_for_rate(user):
    """0 when the person may ask the model now, else the seconds to wait. Only reviews where the model answered count."""
    now = timezone.now()
    live = entries(now - timedelta(hours=1)).filter(user=user, detail__startswith="live").order_by("created_at")
    if live.count() < config.calls_per_hour():
        return 0
    return max(1, int((live.first().created_at + timedelta(hours=1) - now).total_seconds()) + 1)


def why_not(language, chain, base, user):
    """(code, wait) why the model is not asked now, or ("", 0) when it may be."""
    if config.mode() != "live":
        return "mode_off", 0
    if language not in config.live_languages():
        return "language", 0
    if not chain.has_providers():
        return "no_key", 0
    if tokens_used_today() >= config.daily_token_budget():
        return "budget", 0
    if any(c["code"] == "text_suspicious" for c in base["checks"]):
        return "injection", 0  # the file has text that reads like an order: the model is not asked at all
    wait = wait_for_rate(user)
    return ("rate_limit", wait) if wait else ("", 0)


def formulas_block(case, base, language):
    fit, pay, late = case.affordability, case.payments, case.payments["overdue_installments_now"]
    checks = [{"code": c["code"], "level": c["level"], "text": memo.check_text(c["code"], c["params"], language)} for c in base["checks"]]
    if not checks:
        checks = [{"code": "all_clear", "level": "ok", "text": memo.check_text("all_clear", {}, language)}]
    return {
        "affordability": {"payment_kzt": fit["payment_kzt"], "income_kzt": fit["income_kzt"], "percent": fit["payment_to_income_percent"],
                          "limit_percent": fit["limit_percent"], "formula": memo.formula_line(fit, language)},
        "late": {"overdue_installments": late, "paid_late_before": pay["installments_paid_or_ever_late"]},
        "history": {"other_loans": len(case.history), "active": sum(1 for h in case.history if h["status"] == Loan.Status.DISBURSED)},
        "checks": checks,
    }


def review(user, loan_id, language, provider_chain=None):
    """The payload of the API: the verdict, the block of formulas and the block of the model (with a reason when it is empty)."""
    loan = get_object_or_404(Loan.objects.select_related("client", "product"), pk=loan_id)
    if loan.status != Loan.Status.APPLIED:
        raise services.ServiceError(_("This loan is not waiting for a decision."))
    language = language if language in ("en", "ru", "kk") else "en"
    case = tools.collect(loan)
    base = rules.evaluate(case)
    if isinstance(provider_chain, providers.Chain):
        chain = provider_chain
    else:
        chain = providers.Chain(provider_chain) if provider_chain is not None else providers.default_chain()
    reason, wait = why_not(language, chain, base, user)
    # The model is called only now; opening a loan page with the AI off writes nothing.
    # A text that reads like an order (injection) is written too: somebody tried to steer the model.
    asked = not reason or reason == "injection"
    ai = {"status": "off", "reason_code": reason, "reason": "", "summary": "", "flags": [], "questions": [], "provider": "", "model": "", "notice": ""}
    verdict, tokens, mode = base["verdict"], 0, "stub"
    if not reason:
        out = model.ask(case, base, language, chain)
        tokens = out.prompt_tokens + out.completion_tokens
        reason = out.fallback
        if out.answer is not None:
            try:
                got = validate.clean(out.answer, case, base["verdict"])
            except Exception:  # a strange answer must never become an error page
                log.exception("AI review answer could not be checked for loan %s", loan.pk)
                got, reason = None, "bad_output"
            if got is not None:
                verdict, mode = got["verdict"], "live"
                ai.update(status="ok", summary=got["summary"], flags=got["flags"], questions=got["questions"], provider=out.provider, model=out.model,
                          notice=memo.removed_text(language) if got["removed"] else "")
    if ai["status"] != "ok":
        status = "limit" if reason in ("budget", "rate_limit") else "failed" if reason in ("provider_failed", "bad_output") else "blocked" if reason == "injection" else "off"
        ai.update(status=status, reason_code=reason, reason=memo.reason_text(reason, language, sec=wait))
    if asked:  # the audit line counts the tokens and the hourly limit; a page view without a model call is not an action
        services.audit(user, "loan.ai_review", loan, f"{mode} {verdict} tok={tokens}" + (f" {reason}" if reason else ""))
    return {"loan_id": loan.pk, "verdict": verdict, "base_verdict": base["verdict"], "mode": mode, "formulas": formulas_block(case, base, language), "ai": ai}
