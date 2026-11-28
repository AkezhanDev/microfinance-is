"""Numbers for the tiles above the Unmatched list and the filters of the run log. No bank text is returned."""
import re
from datetime import timedelta

from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from ..models import AiReconcileRun, UnmatchedPayment
from . import view

GUARD = ["injection_suspected"]  # in stub mode the guard shows only as a rule code, in live mode also as the reason "injection"
POST = Q(action="post_to_loan")
INJECTION = Q(fallback_reason="injection") | Q(result__codes__contains=GUARD) | Q(result__rules__codes__contains=GUARD)
VERDICT_FILTERS = {
    "blocked": INJECTION,
    "ready": POST & Q(confidence="high") & ~INJECTION,
    "check": POST & ~Q(confidence="high") & ~INJECTION,
    "human": ~POST & ~INJECTION,
}
SOURCE_FILTERS = {"ai": Q(mode="live"), "rules": ~Q(mode="live")}
_LONG_TOKEN = re.compile(r"[A-Za-z0-9_\-]{24,}")


def summary():
    """Open rows and their last suggestions, and the runs of the last 24 hours."""
    open_ids = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN).values_list("pk", flat=True)
    latest = (AiReconcileRun.objects.filter(unmatched_id__in=open_ids)
              .order_by("unmatched_id", "-created_at", "-run_id").distinct("unmatched_id"))
    verdicts, sources = dict.fromkeys(view.VERDICTS, 0), {"ai": 0, "rules": 0}
    for run in latest:
        verdicts[view.verdict_of(run.result, run.fallback_reason)] += 1
        sources["ai" if run.mode == "live" else "rules"] += 1
    day = AiReconcileRun.objects.filter(created_at__gte=timezone.now() - timedelta(hours=24))
    totals = day.aggregate(p=Sum("prompt_tokens"), c=Sum("completion_tokens"), ms=Avg("latency_ms"))
    fallbacks = {row["fallback_reason"]: row["n"] for row in day.exclude(fallback_reason="").values("fallback_reason").annotate(n=Count("pk"))}
    return {"open_rows": len(open_ids), "with_suggestion": sum(verdicts.values()), "verdict_counts": verdicts,
            "source_counts": sources, "fallback_counts": fallbacks,
            "tokens_24h": (totals["p"] or 0) + (totals["c"] or 0), "avg_ms": int(totals["ms"] or 0)}


def clean_error(text):
    """An error text without line breaks and without anything that looks like a key (long unbroken tokens)."""
    text = "".join(ch for ch in str(text or "") if ch.isprintable())
    return _LONG_TOKEN.sub("...", text)[:200]


def filter_runs(runs, verdict="", source=""):
    if verdict in VERDICT_FILTERS:
        runs = runs.filter(VERDICT_FILTERS[verdict])
    if source in SOURCE_FILTERS:
        runs = runs.filter(SOURCE_FILTERS[source])
    return runs


def run_row(r):
    """One line of the run log."""
    return {
        "run_id": r.pk, "unmatched_id": r.unmatched_id, "bank_ref": r.unmatched.bank_ref,
        "created_at": r.created_at.isoformat(), "user": r.created_by.username if r.created_by else None,
        "language": r.language, "mode": r.mode, "fallback_reason": r.fallback_reason, "provider": r.provider,
        "model": r.model, "tokens": r.prompt_tokens + r.completion_tokens, "latency_ms": r.latency_ms,
        "rule_action": r.rule_action, "rule_confidence": r.rule_confidence, "action": r.action,
        "loan_id": r.loan_id, "confidence": r.confidence, "steps": [{"tool": s.get("tool"), "ms": s.get("ms")} for s in r.steps],
        "tools": [s.get("tool") for s in r.steps], "verdict": view.verdict_of(r.result, r.fallback_reason),
        "source": "ai" if r.mode == "live" else "rules", "error": clean_error(r.error),
    }
