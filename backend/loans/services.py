"""Business logic. Views only call these functions.

Every function that changes more than one table runs inside transaction.atomic(),
so it is "all steps or nothing".
"""
import calendar
import io
from datetime import date, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from django.core.management import call_command
from django.db import transaction
from django.db.models import F, Max, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from . import trust
from .models import (
    AuditLog,
    Installment,
    Loan,
    LoanBalance,
    LoanChange,
    LoanDecision,
    Payment,
    Role,
    UnmatchedPayment,
)

CENT = Decimal("0.01")
EARLY_CLOSE_BACKDATE_DAYS = 3  # an early close may be dated this many days back (a bank posts late), not more


class ServiceError(Exception):
    """A business rule was broken. The message is safe to show to the user."""


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def audit(user, action, obj=None, detail=""):
    AuditLog.objects.create(
        user=user if getattr(user, "pk", None) else None,
        action=action,
        object_type=type(obj).__name__ if obj is not None else "",
        object_id=str(obj.pk) if obj is not None else "",
        detail=detail[:300],
    )


# ---------------------------------------------------------------- payment plan


def add_months(start, months):
    year = start.year + (start.month - 1 + months) // 12
    month = (start.month - 1 + months) % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def annuity_payment(amount, annual_rate, term):
    """Equal monthly payment. r = rate per month."""
    amount, r = Decimal(amount), Decimal(annual_rate) / Decimal(1200)
    if r == 0:
        return money(amount / term)
    return money(amount * r / (1 - (1 + r) ** (-term)))


def annuity_schedule(amount, annual_rate, term, start):
    """Returns one dict per month: number, due_date, principal, interest, due.

    The last payment is corrected so the principal is paid back exactly.
    """
    amount = Decimal(amount)
    r = Decimal(annual_rate) / Decimal(1200)
    payment = annuity_payment(amount, annual_rate, term)
    left = amount
    rows = []
    for number in range(1, term + 1):
        interest = money(left * r)
        if number == term:
            principal = left
            due = principal + interest
        else:
            principal = payment - interest
            due = payment
        left -= principal
        rows.append(
            {
                "number": number,
                "due_date": add_months(start, number),
                "principal": money(principal),
                "interest": money(interest),
                "due": money(due),
            }
        )
    return rows


# ---------------------------------------------------------------------- scoring


# The score explanation is saved as short codes ("ratio|35|-10") and turned into a sentence
# only when a page is shown. This way every user reads it in their own language.
def _score_line(code, *args):
    texts = {
        "no_income": lambda p: _("Monthly income is not filled in: -%(points)s points") % {"points": p},
        "ratio_ok": lambda pct, p: _("Monthly payment is %(pct)s%% of income (ok, 0 points lost)") % {"pct": pct},
        "ratio_20": lambda pct, p: _("Monthly payment is %(pct)s%% of income (over 20%%): -%(points)s points")
        % {"pct": pct, "points": p},
        "ratio_35": lambda pct, p: _("Monthly payment is %(pct)s%% of income (over 35%%): -%(points)s points")
        % {"pct": pct, "points": p},
        "ratio_50": lambda pct, p: _("Monthly payment is %(pct)s%% of income (over 50%%): -%(points)s points")
        % {"pct": pct, "points": p},
        "late": lambda n, p: _("%(count)s late payment(s) in the history: -%(points)s points")
        % {"count": n, "points": p},
        "active": lambda n, p: _("%(count)s active loans already: -%(points)s points")
        % {"count": n, "points": p},
        # Trust ladder: only a note (0 points), the discount is in the rate. Args: level, discount, points.
        "trust": lambda level, discount, p: _(
            "Trust ladder level %(level)s: the rate is %(discount)s points lower than the product rate."
        ) % {"level": level, "discount": discount},
    }
    return texts[code](*args)


def explain_notes(notes):
    """Score notes -> list of readable lines in the current language."""
    lines = []
    for raw in (notes or "").splitlines():
        code, *args = raw.split("|")
        try:
            lines.append(str(_score_line(code, *args)))
        except (KeyError, TypeError):
            lines.append(raw)  # an old note that is already a sentence
    return lines


def affordability(income, amount, rate, term):
    """Monthly payment and payment-to-income ratio. ratio and pct are None when there is no income."""
    payment = annuity_payment(amount, rate, term)
    if income <= 0:
        return {"payment": payment, "income": income, "ratio": None, "pct": None}
    ratio = payment / income
    return {"payment": payment, "income": income, "ratio": ratio, "pct": int(ratio * 100)}


def score_application(client, amount, term, rate):
    """Simple explainable score from 0 to 100. Every point lost has a written reason."""
    score = 100
    notes = []
    fit = affordability(client.monthly_income_kzt, amount, rate, term)
    if fit["ratio"] is None:
        score -= 30
        notes.append("no_income|30")
    else:
        ratio, pct = fit["ratio"], fit["pct"]
        if ratio > Decimal("0.5"):
            score -= 40
            notes.append(f"ratio_50|{pct}|40")
        elif ratio > Decimal("0.35"):
            score -= 25
            notes.append(f"ratio_35|{pct}|25")
        elif ratio > Decimal("0.2"):
            score -= 10
            notes.append(f"ratio_20|{pct}|10")
        else:
            notes.append(f"ratio_ok|{pct}|0")
    late = overdue_installments(client).count()
    if late:
        penalty = min(40, 10 * late)
        score -= penalty
        notes.append(f"late|{late}|{penalty}")
    active = Loan.objects.filter(client=client, status=Loan.Status.DISBURSED).count()
    if active >= 2:
        score -= 10
        notes.append(f"active|{active}|10")
    return max(score, 0), "\n".join(notes)


def overdue_installments(client, today=None):
    """Installments of active loans that are past their due date and not fully paid.

    Counted from the dates, not from the saved status: the status is refreshed only by a payment or by
    `manage.py mark_late`, and the free server has no nightly job.
    """
    today = today or timezone.localdate()
    return (
        Installment.objects.filter(loan__client=client, loan__status=Loan.Status.DISBURSED, due_date__lt=today)
        .filter(paid_kzt__lt=F("amount_due_kzt"))
        .exclude(status=Installment.Status.RESTRUCTURED)
    )


def risk_band(score):
    if score is None:
        return ""
    if score >= 70:
        return "low"
    if score >= 40:
        return "medium"
    return "high"


# ------------------------------------------------------------------------ loans


def create_loan(client, officer, product, amount, term):
    if not product.is_active:
        raise ServiceError(_("This product is not active."))
    amount = money(amount)
    if not (product.min_amount_kzt <= amount <= product.max_amount_kzt):
        raise ServiceError(
            _("Amount for this product must be from %(min)s to %(max)s KZT.")
            % {"min": f"{product.min_amount_kzt:,.0f}".replace(",", " "), "max": f"{product.max_amount_kzt:,.0f}".replace(",", " ")}
        )
    if not (product.min_term_months <= term <= product.max_term_months):
        raise ServiceError(
            _("Term for this product must be from %(min)s to %(max)s months.")
            % {"min": product.min_term_months, "max": product.max_term_months}
        )
    if any(row["principal"] < 0 for row in annuity_schedule(amount, product.rate_percent, term, date.today())):
        raise ServiceError(_("Amount is too small for this term."))  # 1 KZT in 60 months: rounding breaks the plan
    with transaction.atomic():
        # Trust ladder: a client with clean closed loans gets a lower rate (see loans/trust.py).
        trust_now = trust.trust_summary(client)
        rate = trust.discounted_rate(product.rate_percent, trust_now["discount_percent"])
        score, notes = score_application(client, amount, term, rate)
        if trust_now["effective_level"] > 0:  # old scores keep their text: no note for level 0
            notes += f"\ntrust|{trust_now['effective_level']}|{trust_now['discount_percent']}|0"
        loan = Loan.objects.create(
            client=client,
            officer=officer,
            product=product,
            amount_kzt=amount,
            term_months=term,
            rate_percent=rate,
            score=score,
            score_notes=notes,
        )
        audit(officer.user, "loan.create", loan, f"{amount} KZT, {term} months")
    return loan


def approval_state(loan):
    """Short facts for the loan page: how many approvals we have and what is missing."""
    approvals = list(
        loan.decisions.filter(decision=LoanDecision.Decision.APPROVE).select_related("employee")
    )
    has_risk = any(d.employee.role == Role.RISK_MANAGER for d in approvals)
    missing_risk = loan.needs_risk_manager and not has_risk
    return {
        "have": len(approvals),
        "need": loan.required_approvals,
        "has_risk": has_risk,
        "missing_risk": missing_risk,
    }


def decide(loan_id, employee, decision, comment=""):
    """Approve or reject. Rules: Lab 04 (maker-checker) and BR-01 (two approvers)."""
    with transaction.atomic():
        loan = Loan.objects.select_for_update().get(pk=loan_id)
        if loan.status != Loan.Status.APPLIED:
            raise ServiceError(_("This loan is not waiting for a decision."))
        if employee.role not in (Role.LOAN_OFFICER, Role.RISK_MANAGER):
            raise ServiceError(_("Your role cannot approve or reject loans."))
        if loan.officer_id == employee.pk:
            raise ServiceError(_("You created this loan. Another employee must decide."))
        if LoanDecision.objects.filter(loan=loan, employee=employee).exists():
            raise ServiceError(_("You already decided on this loan."))
        LoanDecision.objects.create(
            loan=loan, employee=employee, decision=decision, comment=comment.strip()
        )
        if decision == LoanDecision.Decision.REJECT:
            loan.status = Loan.Status.REJECTED
        else:
            state = approval_state(loan)
            if state["have"] >= state["need"] and not state["missing_risk"]:
                loan.status = Loan.Status.APPROVED
        loan.save(update_fields=["status"])
        # Two plain action codes (a test checks that every code has a label in the React app).
        if decision == LoanDecision.Decision.APPROVE:
            audit(employee.user, "loan.approve", loan, f"now {loan.status}")
        else:
            audit(employee.user, "loan.reject", loan, f"now {loan.status}")
    return loan


def disburse(loan_id, user, on_date=None):
    """Pay out the loan. Three steps in ONE transaction:
    1) status = disbursed, 2) payment plan is created, 3) audit record.
    If one step fails, the database undoes all of them.
    """
    with transaction.atomic():
        loan = Loan.objects.select_for_update().get(pk=loan_id)
        if loan.status != Loan.Status.APPROVED:
            raise ServiceError(_("Only an approved loan can be disbursed."))
        on_date = on_date or timezone.localdate()
        rows = annuity_schedule(loan.amount_kzt, loan.rate_percent, loan.term_months, on_date)
        loan.status = Loan.Status.DISBURSED
        loan.disbursed_at = on_date
        loan.save(update_fields=["status", "disbursed_at"])
        Installment.objects.bulk_create(
            [
                Installment(
                    loan=loan,
                    number=r["number"],
                    due_date=r["due_date"],
                    principal_kzt=r["principal"],
                    interest_kzt=r["interest"],
                    amount_due_kzt=r["due"],
                )
                for r in rows
            ]
        )
        audit(user, "loan.disburse", loan, f"{loan.amount_kzt} KZT")
    return loan


# --------------------------------------------------------------------- balances


def balances_for(loan_ids):
    return {b.loan_id: b for b in LoanBalance.objects.filter(loan_id__in=list(loan_ids))}


def loan_balance(loan):
    row = LoanBalance.objects.filter(loan_id=loan.pk).first()
    return row


def portfolio_summary():
    """PAR30 = money in loans that are more than 30 days late / all money still owed."""
    active = LoanBalance.objects.filter(loan__status=Loan.Status.DISBURSED)
    total = active.aggregate(s=Sum("balance"))["s"] or Decimal("0")
    risky = active.filter(days_past_due__gt=30).aggregate(s=Sum("balance"))["s"] or Decimal("0")
    late_amount = active.aggregate(s=Sum("overdue_amount"))["s"] or Decimal("0")
    par30 = (risky / total * 100) if total else Decimal("0")
    return {
        "outstanding": total,
        "par30_amount": risky,
        "par30_percent": par30.quantize(Decimal("0.1")),
        "overdue_amount": late_amount,
        "active_loans": active.count(),
        "late_loans": active.filter(days_past_due__gt=0).count(),
    }


# --------------------------------------------------------------------- payments


def refresh_installment_statuses(today=None, loan=None):
    """The "nightly DPD batch": marks installments paid / late / pending.

    Run it every night (python manage.py mark_late). It is also called after each payment.
    Returns the number of late installments.
    """
    today = today or timezone.localdate()
    qs = Installment.objects.exclude(status=Installment.Status.RESTRUCTURED)
    if loan is not None:
        qs = qs.filter(loan=loan)
    S = Installment.Status
    qs.filter(paid_kzt__gte=F("amount_due_kzt")).exclude(status=S.PAID).update(status=S.PAID)
    not_paid = qs.filter(paid_kzt__lt=F("amount_due_kzt"))
    # was_late is sticky: it is set here and never cleared (the database trigger forbids it).
    not_paid.filter(due_date__lt=today).filter(~Q(status=S.LATE) | Q(was_late=False)).update(
        status=S.LATE, was_late=True
    )
    not_paid.filter(due_date__gte=today).exclude(status=S.PENDING).update(status=S.PENDING)
    return qs.filter(status=S.LATE).count()


def _allocate(loan, amount, paid_at, today=None, refresh=True):
    """Oldest installment first (payment allocation).

    Money that arrives after the due date marks the installment as was_late. Paying on the due date is on time.
    refresh=False: the bank import refreshes the statuses once at the end of the file. Otherwise a payment of
    1 September would mark the October installment late before the October row of the same file is posted.
    """
    left = Decimal(amount)
    installments = (
        loan.installments.select_for_update()
        .exclude(status=Installment.Status.RESTRUCTURED)
        .order_by("number")
    )
    for inst in installments:
        owed = inst.amount_due_kzt - inst.paid_kzt
        if owed <= 0:
            continue
        take = min(owed, left)
        inst.paid_kzt += take
        fields = ["paid_kzt"]
        if paid_at > inst.due_date:
            inst.was_late = True
            fields.append("was_late")
        inst.save(update_fields=fields)
        left -= take
        if left <= 0:
            break
    if refresh:
        refresh_installment_statuses(today=today, loan=loan)
    elif not loan.installments.filter(paid_kzt__lt=F("amount_due_kzt")).exists():
        refresh_installment_statuses(today=today, loan=loan)  # the last payment: mark every installment paid now
    if not loan.installments.filter(paid_kzt__lt=F("amount_due_kzt")).exists():
        loan.status = Loan.Status.CLOSED
        loan.save(update_fields=["status"])


def post_payment(loan_id, amount, paid_at, bank_ref, user=None, today=None, refresh=True):
    """Save one real payment and apply it to the payment plan, in one transaction.

    `today` is only for the demo data: old payments are posted as if it were their own day.
    `refresh` is False only in the bank import (see _allocate).
    """
    amount = money(amount)
    if amount <= 0:
        raise ServiceError(_("Amount must be more than zero."))
    if paid_at > timezone.localdate():
        raise ServiceError(_("Payment date is in the future."))
    with transaction.atomic():
        loan = Loan.objects.select_for_update().get(pk=loan_id)
        if loan.status != Loan.Status.DISBURSED:
            raise ServiceError(
                _("Loan is not active (status: %(status)s).") % {"status": loan.get_status_display()}
            )
        if loan.disbursed_at and paid_at < loan.disbursed_at:
            raise ServiceError(_("Payment date is before the loan was disbursed."))
        balance = loan.installments.aggregate(
            s=Sum(F("amount_due_kzt") - F("paid_kzt"))
        )["s"] or Decimal("0")
        if amount > balance:
            raise ServiceError(_("Amount is bigger than the loan balance."))
        payment = Payment.objects.create(
            loan=loan, amount_kzt=amount, paid_at=paid_at, bank_ref=bank_ref, posted_by=user
        )
        _allocate(loan, amount, paid_at, today, refresh)
        if loan.status == Loan.Status.CLOSED:
            close_pending_changes(loan, user)
        audit(user, "payment.post", payment, f"loan {loan.pk}, {amount} KZT")
    return payment


def resolve_unmatched(unmatched_id, loan_id, user):
    with transaction.atomic():
        item = UnmatchedPayment.objects.select_for_update().get(pk=unmatched_id)
        if item.status != UnmatchedPayment.Status.OPEN:
            raise ServiceError(_("This row is already closed."))
        if item.amount_kzt is None or item.paid_at is None:
            raise ServiceError(_("Amount or date is not valid. Dismiss this row instead."))
        if not Loan.objects.filter(pk=loan_id).exists():
            raise ServiceError(_("Loan not found."))
        payment = post_payment(loan_id, item.amount_kzt, item.paid_at, item.bank_ref, user)
        item.status = UnmatchedPayment.Status.RESOLVED
        item.resolved_by = user
        item.resolved_payment = payment
        item.save()
        audit(user, "unmatched.resolve", item, f"to loan {loan_id}")
    return payment


def dismiss_unmatched(unmatched_id, user, note=""):
    with transaction.atomic():
        item = UnmatchedPayment.objects.select_for_update().get(pk=unmatched_id)
        if item.status != UnmatchedPayment.Status.OPEN:
            raise ServiceError(_("This row is already closed."))
        item.status = UnmatchedPayment.Status.DISMISSED
        item.resolved_by = user
        item.note = note[:300]
        item.save()
        audit(user, "unmatched.dismiss", item, note)


# ---------------------------------------------------------------- restructuring


def remaining_debt(loan):
    return loan.installments.aggregate(s=Sum(F("amount_due_kzt") - F("paid_kzt")))["s"] or Decimal("0")


def close_pending_changes(loan, user):
    """A loan was paid in full: an open restructuring request has nothing left to change, so it is closed as rejected."""
    for change in loan.changes.select_for_update().filter(status=LoanChange.Status.PENDING):
        change.status = LoanChange.Status.REJECTED
        change.decided_at = timezone.now()
        change.save(update_fields=["status", "decided_at"])
        audit(user, "restructure.reject", loan, "loan was paid in full")


# ---------------------------------------------------------------- early repayment


def payoff_quote(loan, on_date=None):
    """What the client must pay today to close the loan now.

    - installments already due: whatever is still unpaid (principal + interest);
    - installments not yet due: only the unpaid principal (their interest is not charged);
    - fee: product.early_repayment_fee_percent of that future principal.
    """
    on_date = on_date or timezone.localdate()
    due_now = Decimal("0")
    future_principal = Decimal("0")
    future_interest = Decimal("0")
    for inst in loan.installments.exclude(status=Installment.Status.RESTRUCTURED):
        if inst.due_date <= on_date:
            due_now += inst.amount_due_kzt - inst.paid_kzt
        else:
            future_principal += max(inst.principal_kzt - inst.paid_kzt, Decimal("0"))
            future_interest += max(inst.amount_due_kzt - max(inst.paid_kzt, inst.principal_kzt), Decimal("0"))
    fee = money(future_principal * loan.product.early_repayment_fee_percent / 100)
    return {
        "due_now_kzt": money(due_now),
        "future_principal_kzt": money(future_principal),
        "fee_kzt": fee,
        "saved_interest_kzt": money(future_interest),
        "total_kzt": money(due_now + future_principal + fee),
    }


def close_early(loan_id, employee, amount, paid_at, bank_ref):
    """Close an active loan before the end of the term, in one transaction.

    The client pays exactly the quote. Future interest is dropped, the loan becomes CLOSED.
    """
    if employee.role != Role.LOAN_OFFICER:
        raise ServiceError(_("Only a loan officer can close a loan early."))
    amount = money(amount)
    bank_ref = (bank_ref or "").strip()
    if not bank_ref:
        raise ServiceError(_("Bank reference is required."))
    if paid_at > timezone.localdate():
        raise ServiceError(_("Payment date is in the future."))
    with transaction.atomic():
        loan = Loan.objects.select_for_update().select_related("product").get(pk=loan_id)
        return _close_early_locked(loan, amount, paid_at, bank_ref, employee.user)


def earliest_close_date(loan, today):
    """The oldest payment date an early close accepts: a few days back, never before the disbursement or the last payment.

    A date far in the past would make the payoff cheaper (fewer installments would be "due" on that day) and would hide
    the overdue interest, so the date of the payment must be close to the day it is posted.
    """
    last_payment = loan.payments.aggregate(last=Max("paid_at"))["last"]
    return max(day for day in (today - timedelta(days=EARLY_CLOSE_BACKDATE_DAYS), loan.disbursed_at, last_payment) if day)


def _close_early_locked(loan, amount, paid_at, bank_ref, user, note="", today=None):
    """The work of closing a loan early. No role check: the caller decides who may do it.

    The caller must already be inside transaction.atomic() with the loan row locked.
    Used by the loan officer (close_early) and by the demo bank (confirm of an early_close request).
    """
    if loan.status != Loan.Status.DISBURSED:
        raise ServiceError(_("Only an active loan can be closed early."))
    if loan.changes.filter(status=LoanChange.Status.PENDING).exists():
        raise ServiceError(_("This loan has a pending restructuring request."))
    if (Payment.objects.filter(bank_ref__iexact=bank_ref).exists()
            or UnmatchedPayment.objects.filter(bank_ref__iexact=bank_ref).exists()):
        raise ServiceError(_("This bank reference is already used."))
    earliest = earliest_close_date(loan, today or timezone.localdate())
    if paid_at < earliest:
        raise ServiceError(_("The payment date cannot be before %(date)s.") % {"date": earliest.isoformat()})
    quote = payoff_quote(loan, paid_at)
    if amount != quote["total_kzt"]:
        raise ServiceError(_("The amount must be exactly %(total)s KZT.") % {"total": quote["total_kzt"]})
    payment = Payment.objects.create(
        loan=loan, amount_kzt=amount, paid_at=paid_at, bank_ref=bank_ref, posted_by=user
    )
    for inst in loan.installments.select_for_update().exclude(status=Installment.Status.RESTRUCTURED):
        if inst.due_date <= paid_at:
            if inst.due_date < paid_at and inst.paid_kzt < inst.amount_due_kzt:
                inst.was_late = True  # it was already overdue when the money came
            inst.paid_kzt = inst.amount_due_kzt
        else:
            inst.paid_kzt = max(inst.paid_kzt, inst.principal_kzt)
            inst.amount_due_kzt = inst.paid_kzt
            inst.interest_kzt = inst.amount_due_kzt - inst.principal_kzt
        inst.status = Installment.Status.PAID
        inst.save(update_fields=["paid_kzt", "amount_due_kzt", "interest_kzt", "status", "was_late"])
    loan.status = Loan.Status.CLOSED
    loan.save(update_fields=["status"])
    audit(user, "loan.close_early", loan,
          f"paid {amount} KZT, fee {quote['fee_kzt']}, interest saved {quote['saved_interest_kzt']}{note}")
    return payment


def request_restructure(loan_id, employee, new_term, comment=""):
    if employee.role != Role.LOAN_OFFICER:
        raise ServiceError(_("Only a loan officer can ask for a restructuring."))
    with transaction.atomic():
        loan = Loan.objects.select_for_update().select_related("product").get(pk=loan_id)
        if loan.status != Loan.Status.DISBURSED:
            raise ServiceError(_("Only an active loan can be restructured."))
        longest = loan.product.max_term_months  # owner decision R6: not longer than the product allows
        if not 1 <= new_term <= longest:
            raise ServiceError(_("New term must be from 1 to %(max)s months.") % {"max": longest})
        if loan.changes.filter(status=LoanChange.Status.PENDING).exists():
            raise ServiceError(_("This loan already has a pending request."))
        unpaid = loan.installments.filter(paid_kzt__lt=F("amount_due_kzt")).count()
        change = LoanChange.objects.create(
            loan=loan,
            requested_by=employee,
            old_term_months=unpaid,
            new_term_months=new_term,
            remaining_kzt=remaining_debt(loan),
            comment=comment.strip(),
        )
        audit(employee.user, "restructure.request", loan, f"{unpaid} -> {new_term} months")
    return change


def split_evenly(total, parts):
    """total in equal parts rounded down to a cent; the last part takes the rest (never negative)."""
    base = (Decimal(total) / parts).quantize(CENT, rounding=ROUND_DOWN)
    return [base] * (parts - 1) + [total - base * (parts - 1)]


def _close_open_installments(loan, today):
    """Closes the open installments before a restructuring. Returns (principal, interest, last number)."""
    principal = interest = Decimal("0")
    last_number = 0
    for inst in loan.installments.select_for_update().order_by("number"):
        last_number = max(last_number, inst.number)
        owed = inst.amount_due_kzt - inst.paid_kzt
        if owed <= 0:
            continue
        open_principal = max(inst.principal_kzt - inst.paid_kzt, Decimal("0"))
        if inst.due_date <= today:
            principal += owed  # due interest is a debt now
        else:
            principal += open_principal
            interest += owed - open_principal
        if inst.paid_kzt > 0:
            inst.principal_kzt = min(inst.paid_kzt, inst.principal_kzt)
            inst.amount_due_kzt = inst.paid_kzt
            inst.interest_kzt = inst.amount_due_kzt - inst.principal_kzt
            inst.status = Installment.Status.PAID
        else:
            inst.principal_kzt = inst.interest_kzt = inst.amount_due_kzt = Decimal("0")
            inst.status = Installment.Status.RESTRUCTURED
        inst.save()
    return principal, interest, last_number


def decide_restructure(change_id, employee, approve):
    """Second person decides. If approved, the loan keeps its loan_id.

    Open installments are closed and the rest of the debt is split into new installments.
    No new interest is added (the total debt stays the same). The debt keeps its two parts:
    - principal = unpaid principal + interest that was already due (it is owed, it is not "future" any more);
    - interest = interest of installments that were not due yet. An early close later still drops only this part.
    Money already paid on an installment counts as principal first, like in payoff_quote.
    """
    if employee.role != Role.RISK_MANAGER:
        raise ServiceError(_("Only a risk manager can decide on a restructuring."))
    with transaction.atomic():
        change = LoanChange.objects.select_for_update().get(pk=change_id)
        if change.status != LoanChange.Status.PENDING:
            raise ServiceError(_("This request is already decided."))
        if change.requested_by_id == employee.pk:
            raise ServiceError(_("You cannot approve your own request."))
        loan = Loan.objects.select_for_update().get(pk=change.loan_id)
        change.decided_by = employee
        change.decided_at = timezone.now()
        if not approve:
            change.status = LoanChange.Status.REJECTED
            change.save()
            audit(employee.user, "restructure.reject", loan)
            return change
        if loan.status != Loan.Status.DISBURSED:
            raise ServiceError(_("Only an active loan can be restructured."))
        today = timezone.localdate()
        principal, interest, last_number = _close_open_installments(loan, today)
        remaining = principal + interest
        term = change.new_term_months
        if interest < CENT * term:  # a few cents of interest cannot be split into every month: they join the principal
            principal, interest = principal + interest, Decimal("0")
        if remaining < CENT * term:
            raise ServiceError(_("The rest of the debt is too small for this term. Choose a shorter term."))
        new_rows = [
            Installment(loan=loan, number=last_number + k, due_date=add_months(today, k),
                        principal_kzt=p, interest_kzt=i, amount_due_kzt=p + i)
            for k, (p, i) in enumerate(zip(split_evenly(principal, term), split_evenly(interest, term)), start=1)
        ]
        Installment.objects.bulk_create(new_rows)
        change.status = LoanChange.Status.APPROVED
        change.remaining_kzt = remaining
        change.save()
        audit(employee.user, "restructure.approve", loan, f"{remaining} KZT in {term} months")
    return change


# ----------------------------------------------------------------------- backup


def backup_json():
    """All data (users, clients, loans, payments ...) as one JSON text. Offline backup."""
    out = io.StringIO()
    # loans.loanbalance is a database VIEW (calculated), it is not data to save.
    call_command("dumpdata", "auth.user", "loans", exclude=["loans.loanbalance"], indent=1, stdout=out)
    return out.getvalue()
