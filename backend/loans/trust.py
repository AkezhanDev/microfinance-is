"""Trust ladder: a client who closes loans without being late climbs a ladder.

One sentence: every loan that was closed without a single late installment is a "clean loan",
and each clean loan lifts the client one level (up to level 4) to a bigger advisory limit and a lower rate.

- Clean loan: status closed, and no installment of it has was_late = true.
- Level = min(4, number of clean loans).
- An overdue installment right now pauses the benefits (limit and discount are 0). The level stays visible.
- The limit is advice only: it never blocks a loan and never changes a score.
- The discount (percentage points off the annual rate) is applied when a loan is created (services.create_loan).
"""
from decimal import Decimal

from django.db.models import Exists, OuterRef
from django.utils.translation import gettext as _

from .models import Installment, Loan

MAX_LEVEL = 4

# Level -> (name key, advisory limit in KZT, discount in percentage points). Written in docs/DATABASE.md too.
LEVELS = [
    ("newcomer", Decimal("300000.00"), 0),
    ("reliable", Decimal("600000.00"), 1),
    ("trusted", Decimal("1000000.00"), 2),
    ("premium", Decimal("2000000.00"), 3),
    ("gold", Decimal("3000000.00"), 4),
]

MIN_RATE = Decimal("1")  # a discount never brings the rate below 1% (and never above the product rate)


def discounted_rate(product_rate, discount):
    rate = Decimal(product_rate)
    return max(rate - discount, min(rate, MIN_RATE)).quantize(Decimal("0.01"))


def level_label(name):
    """The level name in the current language (kept as plain _() calls so the text scripts find them)."""
    return {
        "newcomer": _("Newcomer"),
        "reliable": _("Reliable"),
        "trusted": _("Trusted"),
        "premium": _("Premium"),
        "gold": _("Gold"),
    }[name]


def _closed_loans(client):
    """Closed loans of the client, each with a flag: did it have a late installment?"""
    was_late = Installment.objects.filter(loan=OuterRef("pk"), was_late=True)
    loans = Loan.objects.filter(client=client, status=Loan.Status.CLOSED)
    return loans.annotate(had_late=Exists(was_late))


def has_overdue(client):
    return Installment.objects.filter(loan__client=client, status=Installment.Status.LATE).exists()


def _money(value):
    return f"{value:,.0f}".replace(",", " ")  # 1 000 000, like the pages


def _step(level):
    name, limit, discount = LEVELS[level]
    return {"level": level, "name": name, "limit_kzt": limit, "discount_percent": discount}


def trust_summary(client, extra=0):
    """Everything the pages show about the trust ladder of one client.

    extra = "what if I close this many more loans on time". The pause for an overdue installment is not
    applied then: closing loans on time means the overdue amount was paid.
    """
    loans = list(_closed_loans(client))
    clean = sum(1 for loan in loans if not loan.had_late)
    late_closed = len(loans) - clean
    level = min(MAX_LEVEL, clean + extra)
    paused = extra == 0 and has_overdue(client)
    current = _step(level)
    benefits = {"limit_kzt": Decimal("0.00"), "discount_percent": 0} if paused else current
    nxt = None
    if level < MAX_LEVEL:
        nxt = {**_step(level + 1), "clean_loans_needed": 1}
    return {
        "level": level,
        "name": current["name"],
        "effective_level": 0 if paused else level,
        "clean_loans": clean,
        "extra": extra,
        "paused": paused,
        "limit_kzt": benefits["limit_kzt"],
        "discount_percent": benefits["discount_percent"],
        "next": nxt,
        "ladder": [_step(i) for i in range(MAX_LEVEL + 1)],
        "lines": _lines(current, nxt, clean, late_closed, extra, paused),
    }


def _lines(current, nxt, clean, late_closed, extra, paused):
    """The reasons, one short sentence each, in the language of the request."""
    lines = [_("You closed %(count)s loan(s) without being late.") % {"count": clean}]
    if late_closed:
        lines.append(
            _("%(count)s closed loan(s) had a late payment and do not count.") % {"count": late_closed}
        )
    if extra:
        lines.append(
            _("If you close %(extra)s more loan(s) on time you reach level %(level)s (%(name)s).")
            % {"extra": extra, "level": current["level"], "name": level_label(current["name"])}
        )
    lines.append(
        _("Level %(level)s of %(max)s (%(name)s): advisory limit %(limit)s KZT, rate %(discount)s points lower.")
        % {
            "level": current["level"], "max": MAX_LEVEL, "name": level_label(current["name"]),
            "limit": _money(current["limit_kzt"]), "discount": current["discount_percent"],
        }
    )
    if paused:
        lines.append(_("You have an overdue payment. Your benefits are paused until you pay it."))
    if nxt is None:
        lines.append(_("You are at the top level."))
    else:
        lines.append(
            _("To reach level %(level)s (%(name)s) close 1 more loan without being late.")
            % {"level": nxt["level"], "name": level_label(nxt["name"])}
        )
    return lines
