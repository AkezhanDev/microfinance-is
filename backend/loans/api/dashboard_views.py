from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import AuditLog, Loan, LoanChange, Role, UnmatchedPayment
from ..permissions import get_client, get_employee, get_role
from . import present
from .helpers import late_rows, m
from .permissions import ALL_ROLES, DECIDERS, STAFF


class DashboardView(APIView):
    """What the dashboard shows. A block is null when the role has no such block."""

    roles = ALL_ROLES

    @extend_schema(responses={200: dict})
    def get(self, request):
        role = get_role(request.user)
        employee = get_employee(request.user)
        out = {"today": timezone.localdate().isoformat(), "role": role, "summary": None, "my_loans": None,
               "waiting": None, "to_disburse": None, "awaiting_disbursement": None, "my_latest": None, "pending_changes": None,
               "late_rows": None, "unmatched_open": None, "audit_rows": None}
        if role == Role.CLIENT:
            loans = Loan.objects.filter(client=get_client(request.user)).select_related("client", "product")
            out["my_loans"] = present.client_loan_cards(loans)
        if role in STAFF:
            summary = services.portfolio_summary()
            out["summary"] = {k: (m(v) if k.endswith(("amount", "outstanding", "percent")) else v)
                              for k, v in summary.items()}
        if role in DECIDERS:
            waiting = Loan.objects.filter(status=Loan.Status.APPLIED).exclude(officer=employee)
            waiting = waiting.exclude(decisions__employee=employee).select_related("client")
            out["waiting"] = [present.short_loan(loan) for loan in waiting[:8]]
        if role in (Role.LOAN_OFFICER, Role.ADMIN):  # both may disburse
            approved = Loan.objects.filter(status=Loan.Status.APPROVED).select_related("client")
            out["to_disburse"] = [present.short_loan(loan) for loan in approved[:8]]
            out["awaiting_disbursement"] = approved.count()
        if role == Role.LOAN_OFFICER:
            mine = Loan.objects.filter(officer=employee).select_related("client")
            out["my_latest"] = [present.short_loan(loan) for loan in mine[:8]]
        if role == Role.RISK_MANAGER:
            pending = LoanChange.objects.filter(status=LoanChange.Status.PENDING)
            out["pending_changes"] = [
                {**present.change(c), "client_name": c.loan.client.full_name}
                for c in pending.select_related("loan__client", "requested_by", "decided_by")
            ]
        if role in (Role.COLLECTOR, *STAFF):
            out["late_rows"] = [present.late_row(r) for r in late_rows()[:6]]
        if role in (Role.COLLECTOR, Role.ADMIN):
            out["unmatched_open"] = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN).count()
        if role == Role.ADMIN:
            out["audit_rows"] = [present.audit_row(a) for a in AuditLog.objects.select_related("user")[:8]]
        return Response(out)
