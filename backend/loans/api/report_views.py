"""Late clients (+ CSV), search over everything, reports."""
import csv

from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import Loan, LoanBalance, Payment, Role
from ..text_checks import as_id, as_int
from . import present
from .client_views import search_clients
from .helpers import late_rows, m, text_param
from .permissions import STAFF, STAFF_OR_COLLECTOR


FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(value):
    """A text that Excel or Sheets could run as a formula gets a ' in front (CSV injection): a client name is free text."""
    return "'" + value if isinstance(value, str) and value.startswith(FORMULA_START) else value


class CollectionsView(APIView):
    roles = STAFF_OR_COLLECTOR

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"results": [present.late_row(r) for r in filtered_late_rows(request)]})


def filtered_late_rows(request):
    """The late list, with the optional filter "at least N days late" (the same for the page and the CSV)."""
    rows = late_rows()
    days = as_int(text_param(request, "min_days"))
    if days is not None:
        rows = [r for r in rows if r["days_past_due"] >= days]
    return rows


class CollectionsCsvView(APIView):
    roles = STAFF_OR_COLLECTOR

    @extend_schema(responses={(200, "text/csv"): bytes})
    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="late-clients.csv"'
        writer = csv.writer(response)
        writer.writerow(["loan_id", "full_name", "phone", "overdue_amount_kzt", "days_past_due"])
        for r in filtered_late_rows(request):
            writer.writerow([r["loan_id"], safe_cell(r["full_name"]), r["phone"], r["overdue_amount"], r["days_past_due"]])
        services.audit(request.user, "collections.export")
        return response


class SearchView(APIView):
    roles = STAFF

    @extend_schema(responses={200: dict})
    def get(self, request):
        q = text_param(request, "q")
        out = {"q": q, "clients": [], "loans": [], "payments": []}
        if q:
            # Payments are found by the bank reference, the loan number and the client name.
            loan_cond = Q(client__full_name__icontains=q)
            pay_cond = Q(bank_ref__icontains=q) | Q(loan__client__full_name__icontains=q)
            number = as_id(q.lstrip("#№ "))  # "#101" and "№101" are loan numbers too
            if number:
                loan_cond |= Q(pk=number)
                pay_cond |= Q(loan_id=number)
            loans = Loan.objects.filter(loan_cond).select_related("client")[:10]
            payments = Payment.objects.filter(pay_cond).select_related("loan__client").order_by("-paid_at", "-pk")[:10]
            out["clients"] = [present.client_short(c) for c in search_clients(q)[:10]]
            out["loans"] = [present.short_loan(loan) for loan in loans]
            out["payments"] = [present.payment(p) for p in payments]
        return Response(out)


class ReportsView(APIView):
    roles = (Role.RISK_MANAGER, Role.ADMIN)

    @extend_schema(responses={200: dict})
    def get(self, request):
        summary = services.portfolio_summary()
        by_status = Loan.objects.values("status").annotate(n=Count("pk"), total=Sum("amount_kzt")).order_by("status")
        by_officer = (
            Loan.objects.values("officer__full_name")
            .annotate(n=Count("pk"), total=Sum("amount_kzt"))
            .order_by("-total")
        )
        late_by_officer = (
            LoanBalance.objects.filter(loan__status=Loan.Status.DISBURSED, days_past_due__gt=0)
            .values("loan__officer__full_name")
            .annotate(n=Count("pk"), late=Sum("overdue_amount"))
            .order_by("-late")
        )
        return Response({
            "summary": {"active_loans": summary["active_loans"], "late_loans": summary["late_loans"],
                        "outstanding": m(summary["outstanding"]), "overdue_amount": m(summary["overdue_amount"]),
                        "par30_amount": m(summary["par30_amount"]), "par30_percent": m(summary["par30_percent"])},
            "by_status": [{"status": r["status"], "count": r["n"], "total": m(r["total"])} for r in by_status],
            "by_officer": [{"officer": r["officer__full_name"], "count": r["n"], "total": m(r["total"])}
                           for r in by_officer],
            "late_by_officer": [{"officer": r["loan__officer__full_name"], "count": r["n"], "late": m(r["late"])}
                                for r in late_by_officer],
        })
