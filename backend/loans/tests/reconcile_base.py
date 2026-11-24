"""Shared set-up for the reconciliation tests: named clients, loans and unmatched rows."""
import os
from decimal import Decimal
from itertools import count
from unittest import mock

from loans import services
from loans.models import AuditLog, Installment, Loan, Payment, UnmatchedPayment

from .api_base import ApiBase
from .helpers import ago, make_active_loan, make_client

_n = count(1)


def make_row(**kw):
    """One open unmatched row. Pass any field to change it."""
    data = {"bank_ref": f"T-{next(_n)}", "raw_loan_ref": "", "raw_amount": "10000", "raw_date": str(ago(2)),
            "amount_kzt": Decimal("10000"), "paid_at": ago(2), "reason": "Loan number is missing", "description": ""}
    data.update(kw)
    return UnmatchedPayment.objects.create(**data)


def snapshot():
    """The business tables as plain data: a suggestion must never change any of it."""
    return {
        "payments": list(Payment.objects.order_by("pk").values_list("pk", "loan_id", "amount_kzt", "paid_at", "bank_ref")),
        "installments": list(Installment.objects.order_by("pk").values_list("pk", "paid_kzt", "status", "was_late")),
        "loans": list(Loan.objects.order_by("pk").values_list("pk", "status", "amount_kzt")),
        "unmatched": list(UnmatchedPayment.objects.order_by("pk").values_list("pk", "status", "note", "resolved_payment_id")),
    }


class ReconcileBase(ApiBase):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""})  # a shell setting must not leak in
        env.start()
        self.addCleanup(env.stop)
        self.aigerim = make_client("Aigerim Bekova", income=5_000_000)
        self.marat = make_client("Marat Seitkali", income=5_000_000)
        self.dana = make_client("Dana Omarova", income=5_000_000)
        self.madina = make_client("Madina Tokova", income=5_000_000)
        self.l_aig = make_active_loan(self.s, self.aigerim, self.product, 300_000, 6, disbursed=ago(70))
        self.l_mar = make_active_loan(self.s, self.marat, self.product, 600_000, 12, disbursed=ago(70))
        self.l_dana = make_active_loan(self.s, self.dana, self.product, 300_000, 6, disbursed=ago(70))
        self.l_dana_new = services.create_loan(self.dana, self.s["officer1"], self.product, 200_000, 6)  # applied only
        self.l_closed = make_active_loan(self.s, self.madina, self.product, 100_000, 3, disbursed=ago(300))
        for inst in self.l_closed.installments.all():
            services.post_payment(self.l_closed.pk, inst.amount_due_kzt, inst.due_date, f"C-{inst.number}", None, today=inst.due_date)
        self.l_closed.refresh_from_db()
        self.collector = self.s["collector"].user
        self.admin = self.s["admin"].user

    def installment(self, loan):
        """The amount of the first unpaid installment of a loan."""
        inst = loan.installments.order_by("number").first()
        return inst.amount_due_kzt - inst.paid_kzt

    def audit_count(self, action="payment.ai_suggest"):
        return AuditLog.objects.filter(action=action).count()
