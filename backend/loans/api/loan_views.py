"""Loans. Each view checks the role, calls services, returns JSON."""
from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils.translation import gettext as _

from .. import mock_bank, services
from ..models import Loan, LoanBalance, LoanChange, Role
from ..permissions import get_client, get_employee, get_role
from ..text_checks import as_id
from . import present
from .helpers import local_date, m, paginate, text_param
from .permissions import ALL_ROLES, DECIDERS, STAFF
from .serializers import (
    CloseEarlySerializer,
    DecisionSerializer,
    LoanCreateSerializer,
    RestructureDecisionSerializer,
    RestructureRequestSerializer,
)


class LoanListView(APIView):
    roles = {"GET": STAFF, "POST": (Role.LOAN_OFFICER,)}

    @extend_schema(responses={200: dict})
    def get(self, request):
        q = text_param(request, "q")
        status = text_param(request, "status")
        loans = Loan.objects.select_related("client", "product")
        if status in Loan.Status.values:
            loans = loans.filter(status=status)
        if q:
            cond = Q(client__full_name__icontains=q)
            if as_id(q):
                cond |= Q(pk=as_id(q))
            loans = loans.filter(cond)
        return Response(paginate(request, loans, present.loan_rows))

    @extend_schema(request=LoanCreateSerializer, responses={201: dict})
    def post(self, request):
        data = LoanCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        d = data.validated_data
        loan = services.create_loan(d["client"], get_employee(request.user), d["product"],
                                    d["amount_kzt"], d["term_months"])
        return Response(loan_detail(loan, request.user), status=201)


def loan_detail(loan, user):
    """The loan page. The `can_*` flags are decided here, on the server, with the old view's logic."""
    role = get_role(user)
    employee = get_employee(user)
    is_client = role == Role.CLIENT
    decisions = list(loan.decisions.select_related("employee"))
    pending = present.pending_change_of(loan)
    applied = loan.status == Loan.Status.APPLIED
    my_decision = employee is not None and any(d.employee_id == employee.pk for d in decisions)
    can_decide = (role in DECIDERS and applied and loan.officer_id != employee.pk and not my_decision)
    bal = LoanBalance.objects.filter(loan=loan).first()
    state = services.approval_state(loan)
    out = {
        "id": loan.pk,
        "status": loan.status,
        "client": {"id": loan.client_id, "full_name": loan.client.full_name},
        "product": loan.product.name,
        "officer": loan.officer.full_name,
        "amount_kzt": m(loan.amount_kzt),
        "term_months": loan.term_months,
        "rate_percent": m(loan.rate_percent),
        "applied_at": local_date(loan.applied_at),
        "disbursed_at": loan.disbursed_at.isoformat() if loan.disbursed_at else None,
        "balance": present.balance(bal, loan) if loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED) else None,
        "installments": [present.installment(i) for i in loan.installments.all()],
        "payments": [present.payment(p, with_client=False) for p in loan.payments.all()[:20]],
        "pending_change": present.change(pending) if pending else None,
        "changes": [present.change(c) for c in loan.changes.select_related("requested_by", "decided_by")],
        # The client role does not see the score or the decisions (same as the old page).
        "score": None if is_client else loan.score,
        "band": None if is_client else services.risk_band(loan.score),
        "score_lines": [] if is_client else services.explain_notes(loan.score_notes),
        "approval": None if is_client else {**state, "needs_risk_manager": loan.needs_risk_manager},
        "decisions": [] if is_client else [present.decision(d) for d in decisions],
        # Read-only facts for the status cards (the client sees only these numbers, not the decisions).
        "review_progress": present.review_progress(loan),
        "awaiting_disbursement": loan.status == Loan.Status.APPROVED,
        "can_decide": can_decide,
        "creator_blocked": role in DECIDERS and applied and loan.officer_id == employee.pk,
        "can_disburse": role in (Role.LOAN_OFFICER, Role.ADMIN) and loan.status == Loan.Status.APPROVED,
        "can_ask_restructure": role == Role.LOAN_OFFICER and loan.status == Loan.Status.DISBURSED and pending is None,
        "can_decide_change": role == Role.RISK_MANAGER and pending is not None,
    }
    active = loan.status == Loan.Status.DISBURSED
    can_close = role == Role.LOAN_OFFICER and active and pending is None
    out["can_close_early"] = can_close
    # The client sees the payoff quote of its own loan (the view above already checked the owner).
    out["payoff"] = (
        {k: m(v) for k, v in services.payoff_quote(loan).items()} if (role in STAFF or is_client) and active else None
    )
    quote = mock_bank.next_payment(loan) if active else None
    out["next_payment"] = present.next_payment(quote)
    out["days_to_next_payment"], out["next_payment_due_date"] = present.due_info(loan)
    # Paid and left principal, for the progress chart (read only).
    shows_plan = loan.status in (Loan.Status.DISBURSED, Loan.Status.CLOSED)
    out["principal"] = present.principal_progress(loan.installments.all()) if shows_plan else None
    # Demo bank buttons (the server decides, React only shows them).
    online = is_client and active and settings.MOCK_BANK_ENABLED
    out["can_pay_online"] = bool(online and quote)
    out["can_close_online"] = bool(online and pending is None)
    return out


class LoanDetailView(APIView):
    roles = ALL_ROLES  # the client role is limited to its own loans below

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        loan = get_object_or_404(Loan.objects.select_related("client", "officer", "product"), pk=pk)
        role = get_role(request.user)
        if role == Role.CLIENT:
            if loan.client_id != get_client(request.user).pk:
                raise PermissionDenied(_("Your role has no access to this page."))
        elif role not in STAFF:
            raise PermissionDenied(_("Your role has no access to this page."))
        return Response(loan_detail(loan, request.user))


def loan_response(pk, user):
    loan = Loan.objects.select_related("client", "officer", "product").get(pk=pk)
    return Response(loan_detail(loan, user))


class LoanDecideView(APIView):
    roles = DECIDERS

    @extend_schema(request=DecisionSerializer, responses={200: dict})
    def post(self, request, pk):
        data = DecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.decide(pk, get_employee(request.user), data.validated_data["decision"],
                        data.validated_data["comment"])
        return loan_response(pk, request.user)


class LoanDisburseView(APIView):
    roles = (Role.LOAN_OFFICER, Role.ADMIN)

    @extend_schema(request=None, responses={200: dict})
    def post(self, request, pk):
        services.disburse(pk, request.user)
        return loan_response(pk, request.user)


class RestructureRequestView(APIView):
    roles = (Role.LOAN_OFFICER,)

    @extend_schema(request=RestructureRequestSerializer, responses={200: dict})
    def post(self, request, pk):
        data = RestructureRequestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.request_restructure(pk, get_employee(request.user), data.validated_data["new_term_months"],
                                     data.validated_data["comment"])
        return loan_response(pk, request.user)


class CloseEarlyView(APIView):
    roles = (Role.LOAN_OFFICER,)

    @extend_schema(request=CloseEarlySerializer, responses={200: dict})
    def post(self, request, pk):
        get_object_or_404(Loan, pk=pk)
        data = CloseEarlySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        d = data.validated_data
        services.close_early(pk, get_employee(request.user), d["amount_kzt"],
                             d.get("paid_at") or timezone.localdate(), d["bank_ref"])
        return loan_response(pk, request.user)


class RestructureDecideView(APIView):
    roles = (Role.RISK_MANAGER,)

    @extend_schema(request=RestructureDecisionSerializer, responses={200: dict})
    def post(self, request, pk):
        data = RestructureDecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        change = get_object_or_404(LoanChange, pk=pk)
        services.decide_restructure(pk, get_employee(request.user), data.validated_data["decision"] == "approve")
        return loan_response(change.loan_id, request.user)
