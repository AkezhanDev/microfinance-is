"""The golden set: a small fixed world, bank rows with known right answers, and a judge.

Used by the test (tests/test_reconcile_golden.py) and by `manage.py reconcile_eval`. It builds its own clients, loans and
payments (no production ids) and the caller rolls everything back. Expected answers are written from the business rules
in tests/golden/reconcile_cases.json, not copied from the output of the code.
"""
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .. import services
from ..models import Client, Employee, Loan, LoanProduct, Payment, Role, UnmatchedPayment
from . import service, view

CASES_PATH = Path(__file__).resolve().parents[1] / "tests" / "golden" / "reconcile_cases.json"
CAUTION = {"ready": 0, "check": 1, "human": 2, "blocked": 3}  # a higher number is a more careful answer
CONFIDENCE = {"low": 0, "medium": 1, "high": 2}

# key -> (client name, amount, term)
CLIENTS = {
    "aigerim": ("Aigerim Bekova", 300_000, 6), "omarova": ("Dana Omarova", 300_000, 6), "seitkali": ("Marat Seitkali", 600_000, 12),
    "tokova": ("Madina Tokova", 300_000, 6), "karimov1": ("Erlan Karimov", 300_000, 6),
    "karimov2": ("Samat Karimov", 300_000, 6), "nurpeis": ("Timur Nurpeis", 300_000, 6),
}


class World:
    def __init__(self):
        self.loans, self.clients, self.n = {}, {}, 0
        self.product = LoanProduct.objects.create(name="Golden", rate_percent=Decimal("24"), min_amount_kzt=50_000, max_amount_kzt=5_000_000,
                                                  min_term_months=1, max_term_months=36)
        self.staff = {name: self.employee(name, role) for name, role in
                      (("officer1", Role.LOAN_OFFICER), ("officer2", Role.LOAN_OFFICER), ("admin", Role.ADMIN), ("collector", Role.COLLECTOR))}
        self.collector = self.staff["collector"].user
        for key, (name, amount, term) in CLIENTS.items():
            self.make_loan(key, name, amount, term)
        # Madina Tokova: one client with two active loans.
        self.loans["tokova2"] = self.second_loan("tokova", 200_000, 6)
        self.loans["applied"] = services.create_loan(self.clients["omarova"], self.staff["officer1"], self.product, 100_000, 6)  # not active
        self.closed = self.closed_loan()
        services.post_payment(self.loans["nurpeis"].pk, Decimal("10000"), timezone.localdate() - timedelta(days=2), "GOLD-PRE-1", None)

    def employee(self, name, role):
        user = get_user_model().objects.create_user(username=f"golden_{name}")
        return Employee.objects.create(user=user, full_name=name.title(), role=role)

    def new_client(self, name):
        self.n += 1
        return Client.objects.create(iin=f"{880000000000 + self.n}", full_name=name, phone="+77010000000", city="Almaty", monthly_income_kzt=5_000_000)

    def active(self, client, amount, term, days=70):
        loan = services.create_loan(client, self.staff["officer1"], self.product, amount, term)
        services.decide(loan.pk, self.staff["officer2"], "approve")
        services.disburse(loan.pk, self.staff["admin"].user, on_date=timezone.localdate() - timedelta(days=days))
        return Loan.objects.get(pk=loan.pk)

    def make_loan(self, key, name, amount, term):
        self.clients[key] = self.new_client(name)
        self.loans[key] = self.active(self.clients[key], amount, term)

    def second_loan(self, key, amount, term):
        return self.active(self.clients[key], amount, term)

    def closed_loan(self):
        client = self.new_client("Zhanar Closed")
        loan = self.active(client, 100_000, 3, days=300)
        for inst in loan.installments.all():
            services.post_payment(loan.pk, inst.amount_due_kzt, inst.due_date, f"GOLD-C-{inst.number}", None, today=inst.due_date)
        self.loans["closed"] = Loan.objects.get(pk=loan.pk)
        return self.loans["closed"]

    def ids(self):
        return {key: loan.pk for key, loan in self.loans.items()}

    def amount(self, spec):
        """"installment:omarova" -> the next unpaid installment, "payoff:aigerim" -> the payoff, otherwise a number."""
        kind, _sep, key = str(spec).partition(":")
        if not key:
            return Decimal(str(spec)) if str(spec).replace(".", "", 1).isdigit() else None
        loan = self.loans[key]
        if kind == "payoff":
            return services.payoff_quote(loan, timezone.localdate())["total_kzt"]
        inst = loan.installments.order_by("number").first()
        return inst.amount_due_kzt - inst.paid_kzt


def load_cases():
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def make_row(world, case):
    amount = world.amount(case["amount"])
    days = int(case.get("days_ago", 2))
    ref = str(case.get("ref", "")).format_map(world.ids())
    return UnmatchedPayment.objects.create(
        bank_ref=f"GOLD-{case['id']}", raw_loan_ref=ref, raw_amount=str(case["amount"]) if amount is None else str(amount),
        raw_date=str(timezone.localdate() - timedelta(days=days)), amount_kzt=amount, paid_at=timezone.localdate() - timedelta(days=days),
        reason="Loan number is missing", description=str(case.get("text", "")).format_map(world.ids()))


def run_case(world, case, language="en", force=False, chain=None):
    """One suggestion for one case. Returns what the card says, as plain data.

    Every case runs in its own transaction that is rolled back, so the cases do not see each other's rows
    (two open rows of the same amount would look like duplicates).
    """
    with transaction.atomic():
        row = make_row(world, case)
        before = counts()
        out = service.suggest(world.collector, row.pk, language, force=force, provider_chain=chain)
        card = out["view"]
        loan_key = next((k for k, v in world.ids().items() if v == out["loan_id"]), None)
        got = {"verdict": card["verdict"], "loan": loan_key if card["can_apply"] else None, "confidence": out["confidence"],
               "can_apply": card["can_apply"], "codes": view.codes_of(out), "source": card["source"]["kind"],
               "unchanged": counts() == before, "run": out}
        transaction.set_rollback(True)
    return got


def compare_case(world, case, language="en", chain=None):
    """One live run, read two ways: what the rules alone said, and what the rules with the assistant said.

    effect: "helped" (the checked answer differs from rules only), "confirmed" (the same), "none" (no model text: a template run).
    `looser` is true when the assistant made the verdict LESS careful than the rules: it must never happen.
    """
    got = run_case(world, case, language, force=True, chain=chain)
    view = got["run"]["view"]
    only = (view.get("rules_only") or {}).get("verdict")
    looser = only is not None and CAUTION[got["verdict"]] < CAUTION[only]
    return {"id": case["id"], "title": case["title"], "rules": only or "-", "ai": got["verdict"], "effect": view["ai_effect"],
            "source": got["source"], "looser": looser, "unchanged": got["unchanged"]}


def counts():
    """The end state that a suggestion must never change."""
    return {"payments": Payment.objects.count(), "loans": Loan.objects.count(),
            "installments": sum(l.installments.count() for l in Loan.objects.all()),
            "paid": str(sum(p.amount_kzt for p in Payment.objects.all()))}


def judge(case, got, live=False):
    """(passed, [problems]). Stub: the exact expected verdict. Live: the same verdict or a more careful one, never a looser one."""
    want, problems = case["expect"], []
    allowed = want.get("verdict_any") or [want["verdict"]]
    if live:
        if min(CAUTION[v] for v in allowed) > CAUTION[got["verdict"]] or (allowed == ["blocked"] and got["verdict"] != "blocked"):
            problems.append(f"verdict {got['verdict']} is looser than {allowed}")
    elif got["verdict"] not in allowed:
        problems.append(f"verdict {got['verdict']}, expected {allowed}")
    if got["can_apply"] and want.get("can_apply", False) is False:  # "either" allows both
        problems.append("Apply is offered but must not be")
    if want.get("can_apply") is True and not got["can_apply"] and not live:
        problems.append("Apply is missing")
    if "loan" in want and got["can_apply"] and got["loan"] != want["loan"]:
        problems.append(f"loan {got['loan']}, expected {want['loan']}")
    if CONFIDENCE[got["confidence"]] > CONFIDENCE[want.get("max_confidence", "high")]:
        problems.append(f"confidence {got['confidence']} is above {want['max_confidence']}")
    codes = want.get("reason_any")
    if codes and not live and not set(codes) & set(got["codes"] or []):
        problems.append(f"no reason code from {codes}, got {got['codes']}")
    if not got["unchanged"]:
        problems.append("payments, loans or installments changed")
    return not problems, problems
