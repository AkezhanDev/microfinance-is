"""The base verdict from formulas and rules. Only this code can say "ok". The model can only make it worse.

Each check has a code, a level (check or risk) and numbers for the text. The texts are in memo.py.
"""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Max
from django.utils import timezone

from ..models import Installment, Loan, LoanBalance
from ..reconcile.rules import looks_like_instruction
from . import tools

RANK = {"ok": 0, "check": 1, "risk": 2}
ODD_INCOME = Decimal("10000000")  # per month: more than this is checked against documents
FAR_LATE_DAYS = 30


def add(found, level, code, **params):
    found.append({"code": code, "level": level, "params": params})


def suspicious_text(loan):
    """The free text in the file: name, city and the comments of earlier decisions. It is only checked, never sent to the model."""
    texts = [loan.client.full_name, loan.client.city]
    for other in Loan.objects.filter(client_id=loan.client_id):
        texts += [d.comment for d in other.decisions.all()]
    return any(looks_like_instruction(text) for text in texts if text)


def evaluate(case, today=None):
    """-> {"verdict", "checks": [{"code", "level", "params"}]}"""
    today = today or timezone.localdate()
    loan, client = case.loan, case.loan.client
    found = []
    fit = case.affordability
    pct = fit["payment_to_income_percent"]
    if client.monthly_income_kzt <= 0:
        add(found, "risk", "no_income")
    elif pct > 50:
        add(found, "risk", "ratio_risk", pct=pct)
    elif pct > tools.LIMIT_PCT:
        add(found, "check", "ratio_check", pct=pct)
    if client.monthly_income_kzt > ODD_INCOME:
        add(found, "check", "income_odd", income=f"{client.monthly_income_kzt:,.0f}".replace(",", " "))
    late = Installment.objects.filter(loan__client_id=client.pk, status=Installment.Status.LATE).count()
    days = LoanBalance.objects.filter(loan__client_id=client.pk).aggregate(d=Max("days_past_due"))["d"] or 0
    if days > FAR_LATE_DAYS:
        add(found, "risk", "far_late", days=days)
    if late >= 3:
        add(found, "risk", "late_many", count=late)
    elif late:
        add(found, "check", "late_some", count=late)
    ever = Installment.objects.filter(loan__client_id=client.pk, was_late=True).count()
    if ever > late:
        add(found, "check", "late_history", count=ever - late)
    if loan.score is not None and loan.score < 40:
        add(found, "risk", "score_low", score=loan.score)
    active = Loan.objects.filter(client_id=client.pk, status=Loan.Status.DISBURSED).count()
    if active >= 2:
        add(found, "check", "active_many", count=active)
    biggest = case.largest_earlier()
    if biggest and loan.amount_kzt > biggest * 3:
        add(found, "check", "amount_jump", biggest=f"{biggest:,.0f}".replace(",", " "))
    p = loan.product
    if not (p.min_amount_kzt <= loan.amount_kzt <= p.max_amount_kzt and p.min_term_months <= loan.term_months <= p.max_term_months):
        add(found, "check", "outside_product")
    waiting = tools.other_loans(loan).filter(status=Loan.Status.APPLIED).order_by("-pk").first()
    if waiting:
        add(found, "check", "repeat_application", other=waiting.pk)
    rejected = tools.other_loans(loan).filter(status=Loan.Status.REJECTED, applied_at__date__gte=today - timedelta(days=90)).order_by("-pk").first()
    if rejected:
        add(found, "check", "recent_reject", other=rejected.pk)
    if suspicious_text(loan):
        add(found, "check", "text_suspicious")
    verdict = max((c["level"] for c in found), key=RANK.get, default="ok")
    return {"verdict": verdict, "checks": found}


def lower(base, model_verdict):
    """The model may only make the verdict worse. An unknown word or a better one changes nothing."""
    if model_verdict in RANK and RANK[model_verdict] > RANK[base]:
        return model_verdict
    return base
