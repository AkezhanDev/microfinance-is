import csv
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import services
from .forms import (
    ClientForm,
    DecisionForm,
    ImportForm,
    LoanForm,
    RestructureRequestForm,
    ResolveForm,
)
from .models import (
    AuditLog,
    Client,
    Installment,
    Loan,
    LoanBalance,
    LoanChange,
    LoanDecision,
    Payment,
    Role,
    UnmatchedPayment,
)
from .permissions import get_client, get_employee, get_role, role_required

STAFF = (Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN)
DECIDERS = (Role.LOAN_OFFICER, Role.RISK_MANAGER)


def paginate(request, queryset, per_page=15):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def attach_balances(loans):
    """Puts the calculated balance (from the database view) on each loan object."""
    loans = list(loans)
    balances = services.balances_for(l.pk for l in loans)
    for loan in loans:
        loan.bal = balances.get(loan.pk)
    return loans


# ------------------------------------------------------------------ dashboard


@login_required
def dashboard(request):
    role = get_role(request.user)
    employee = get_employee(request.user)
    ctx = {"today": timezone.localdate()}
    if role == Role.CLIENT:
        loans = Loan.objects.filter(client=get_client(request.user)).select_related("product")
        ctx["my_loans"] = attach_balances(loans)
    if role in STAFF:
        ctx["status_counts"] = {
            row["status"]: row["n"] for row in Loan.objects.values("status").annotate(n=Count("pk"))
        }
        ctx["summary"] = services.portfolio_summary()
    if role in DECIDERS:
        waiting = Loan.objects.filter(status=Loan.Status.APPLIED).exclude(officer=employee)
        waiting = waiting.exclude(decisions__employee=employee).select_related("client")
        ctx["waiting"] = waiting[:8]
    if role == Role.LOAN_OFFICER:
        ctx["to_disburse"] = Loan.objects.filter(status=Loan.Status.APPROVED).select_related("client")[:8]
        ctx["my_loans_list"] = Loan.objects.filter(officer=employee).select_related("client")[:8]
    if role == Role.RISK_MANAGER:
        ctx["pending_changes"] = LoanChange.objects.filter(
            status=LoanChange.Status.PENDING
        ).select_related("loan__client", "requested_by")
    if role in (Role.COLLECTOR, Role.ADMIN):
        ctx["unmatched_open"] = UnmatchedPayment.objects.filter(
            status=UnmatchedPayment.Status.OPEN
        ).count()
    if role in (Role.COLLECTOR,) or role in STAFF:
        ctx["late_rows"] = late_rows()[:6]
    if role == Role.ADMIN:
        ctx["audit_rows"] = AuditLog.objects.select_related("user")[:8]
    return render(request, "loans/dashboard.html", ctx)


# -------------------------------------------------------------------- clients


@role_required(*STAFF)
def client_list(request):
    q = request.GET.get("q", "").strip()
    clients = Client.objects.all()
    if q:
        clients = clients.filter(
            Q(full_name__icontains=q) | Q(iin__startswith=q) | Q(phone__contains=q)
        )
    return render(request, "loans/client_list.html", {"page": paginate(request, clients), "q": q})


@role_required(Role.LOAN_OFFICER, Role.ADMIN)
def client_create(request):
    form = ClientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        client = form.save()
        services.audit(request.user, "client.create", client, client.full_name)
        messages.success(request, _("Client was added."))
        return redirect("client_detail", pk=client.pk)
    return render(request, "loans/form.html", {"form": form, "title": _("New client")})


@role_required(*STAFF)
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    loans = attach_balances(client.loans.select_related("product"))
    return render(request, "loans/client_detail.html", {"client": client, "loans": loans})


# ---------------------------------------------------------------------- loans


@role_required(*STAFF)
def loan_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    loans = Loan.objects.select_related("client", "product")
    if status in Loan.Status.values:
        loans = loans.filter(status=status)
    if q:
        cond = Q(client__full_name__icontains=q)
        if q.isdigit():
            cond |= Q(pk=int(q))
        loans = loans.filter(cond)
    page = paginate(request, loans)
    page.object_list = attach_balances(page.object_list)
    return render(
        request,
        "loans/loan_list.html",
        {"page": page, "q": q, "status": status, "statuses": Loan.Status.choices},
    )


@role_required(Role.LOAN_OFFICER)
def loan_create(request):
    form = LoanForm(request.POST or None, initial={"client": request.GET.get("client")})
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            loan = services.create_loan(
                data["client"],
                get_employee(request.user),
                data["product"],
                data["amount_kzt"],
                data["term_months"],
            )
        except services.ServiceError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, _("Application was created."))
            return redirect("loan_detail", pk=loan.pk)
    from .models import LoanProduct

    return render(
        request,
        "loans/form.html",
        {
            "form": form,
            "title": _("New loan application"),
            "products": LoanProduct.objects.filter(is_active=True),
        },
    )


@login_required
def loan_detail(request, pk):
    loan = get_object_or_404(
        Loan.objects.select_related("client", "officer", "product"), pk=pk
    )
    role = get_role(request.user)
    if role == Role.CLIENT:
        if loan.client_id != get_client(request.user).pk:
            raise PermissionDenied
    elif role not in STAFF:
        raise PermissionDenied
    employee = get_employee(request.user)
    decisions = loan.decisions.select_related("employee")
    state = services.approval_state(loan)
    my_decision = decisions.filter(employee=employee).first() if employee else None
    can_decide = (
        role in DECIDERS
        and loan.status == Loan.Status.APPLIED
        and loan.officer_id != employee.pk
        and my_decision is None
    )
    pending_change = loan.changes.filter(status=LoanChange.Status.PENDING).first()
    ctx = {
        "loan": loan,
        "decisions": decisions,
        "state": state,
        "band": services.risk_band(loan.score),
        "score_lines": services.explain_notes(loan.score_notes),
        "installments": loan.installments.all(),
        "payments": loan.payments.all()[:20],
        "bal": LoanBalance.objects.filter(loan=loan).first(),
        "can_decide": can_decide,
        "creator_blocked": role in DECIDERS
        and loan.status == Loan.Status.APPLIED
        and loan.officer_id == employee.pk,
        "can_disburse": role in (Role.LOAN_OFFICER, Role.ADMIN) and loan.status == Loan.Status.APPROVED,
        "can_ask_restructure": role == Role.LOAN_OFFICER
        and loan.status == Loan.Status.DISBURSED
        and pending_change is None,
        "pending_change": pending_change,
        "can_decide_change": role == Role.RISK_MANAGER and pending_change is not None,
        "changes": loan.changes.select_related("requested_by", "decided_by"),
        "decision_form": DecisionForm(),
        "restructure_form": RestructureRequestForm(),
    }
    return render(request, "loans/loan_detail.html", ctx)


@role_required(*DECIDERS)
@require_POST
def loan_decide(request, pk):
    decision = request.POST.get("decision")
    if decision not in LoanDecision.Decision.values:
        raise PermissionDenied
    form = DecisionForm(request.POST)
    comment = form.cleaned_data["comment"] if form.is_valid() else ""
    try:
        services.decide(pk, get_employee(request.user), decision, comment)
        messages.success(request, _("Your decision was saved."))
    except services.ServiceError as exc:
        messages.error(request, str(exc))
    return redirect("loan_detail", pk=pk)


@role_required(Role.LOAN_OFFICER, Role.ADMIN)
@require_POST
def loan_disburse(request, pk):
    try:
        services.disburse(pk, request.user)
        messages.success(request, _("Loan was disbursed. The payment plan is ready."))
    except services.ServiceError as exc:
        messages.error(request, str(exc))
    return redirect("loan_detail", pk=pk)


@role_required(Role.LOAN_OFFICER)
@require_POST
def restructure_request(request, pk):
    form = RestructureRequestForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Please check the form."))
        return redirect("loan_detail", pk=pk)
    try:
        services.request_restructure(
            pk, get_employee(request.user), form.cleaned_data["new_term_months"], form.cleaned_data["comment"]
        )
        messages.success(request, _("Request was sent to the risk manager."))
    except services.ServiceError as exc:
        messages.error(request, str(exc))
    return redirect("loan_detail", pk=pk)


@role_required(Role.RISK_MANAGER)
@require_POST
def restructure_decide(request, pk):
    change = get_object_or_404(LoanChange, pk=pk)
    approve = request.POST.get("decision") == "approve"
    try:
        services.decide_restructure(pk, get_employee(request.user), approve)
        messages.success(request, _("Restructuring was approved.") if approve else _("Request was rejected."))
    except services.ServiceError as exc:
        messages.error(request, str(exc))
    return redirect("loan_detail", pk=change.loan_id)


# ------------------------------------------------------------------- payments


@role_required(*STAFF, Role.COLLECTOR)
def payment_list(request):
    q = request.GET.get("q", "").strip()
    payments = Payment.objects.select_related("loan__client")
    if q:
        cond = Q(bank_ref__icontains=q)
        if q.isdigit():
            cond |= Q(loan_id=int(q))
        payments = payments.filter(cond)
    return render(request, "loans/payment_list.html", {"page": paginate(request, payments), "q": q})


@role_required(Role.COLLECTOR, Role.ADMIN)
def payment_import(request):
    form = ImportForm(request.POST or None, request.FILES or None)
    result = None
    if request.method == "POST" and form.is_valid():
        try:
            result = services.import_payments_csv(form.cleaned_data["file"], request.user)
            messages.success(request, _("File was processed."))
        except services.ServiceError as exc:
            form.add_error("file", str(exc))
    return render(request, "loans/payment_import.html", {"form": form, "result": result})


@role_required(Role.COLLECTOR, Role.ADMIN)
def unmatched_list(request):
    show = request.GET.get("show", "open")
    items = UnmatchedPayment.objects.all()
    if show == "open":
        items = items.filter(status=UnmatchedPayment.Status.OPEN)
    return render(
        request,
        "loans/unmatched_list.html",
        {"page": paginate(request, items), "show": show, "resolve_form": ResolveForm()},
    )


@role_required(Role.COLLECTOR, Role.ADMIN)
@require_POST
def unmatched_resolve(request, pk):
    form = ResolveForm(request.POST)
    if form.is_valid():
        try:
            services.resolve_unmatched(pk, form.cleaned_data["loan_id"], request.user)
            messages.success(request, _("Payment was posted to the loan."))
        except services.ServiceError as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, _("Enter a loan number."))
    return redirect("unmatched_list")


@role_required(Role.COLLECTOR, Role.ADMIN)
@require_POST
def unmatched_dismiss(request, pk):
    try:
        services.dismiss_unmatched(pk, request.user, request.POST.get("note", ""))
        messages.success(request, _("Row was dismissed."))
    except services.ServiceError as exc:
        messages.error(request, str(exc))
    return redirect("unmatched_list")


# ---------------------------------------------------------------- collections


def late_rows():
    """Uses the database view that holds only name, phone and late amount."""
    from django.db import connection

    with connection.cursor() as cur:
        cur.execute(
            "SELECT loan_id, full_name, phone, overdue_amount, days_past_due "
            "FROM collector_late_list ORDER BY days_past_due DESC, overdue_amount DESC"
        )
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


@role_required(*STAFF, Role.COLLECTOR)
def collections(request):
    rows = late_rows()
    min_days = request.GET.get("min_days", "")
    if min_days.isdigit():
        rows = [r for r in rows if r["days_past_due"] >= int(min_days)]
    return render(request, "loans/collections.html", {"rows": rows, "min_days": min_days})


@role_required(*STAFF, Role.COLLECTOR)
def collections_csv(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="late-clients.csv"'
    writer = csv.writer(response)
    writer.writerow(["loan_id", "full_name", "phone", "overdue_amount_kzt", "days_past_due"])
    for r in late_rows():
        writer.writerow(
            [r["loan_id"], r["full_name"], r["phone"], r["overdue_amount"], r["days_past_due"]]
        )
    services.audit(request.user, "collections.export")
    return response


# --------------------------------------------------------------------- search


@role_required(*STAFF)
def search(request):
    q = request.GET.get("q", "").strip()
    clients = loans = payments = []
    if q:
        clients = Client.objects.filter(
            Q(full_name__icontains=q) | Q(iin__startswith=q) | Q(phone__contains=q)
        )[:10]
        loan_cond = Q(client__full_name__icontains=q)
        pay_cond = Q(bank_ref__icontains=q)
        if q.isdigit():
            loan_cond |= Q(pk=int(q))
            pay_cond |= Q(loan_id=int(q))
        loans = Loan.objects.filter(loan_cond).select_related("client")[:10]
        payments = Payment.objects.filter(pay_cond).select_related("loan__client")[:10]
    return render(
        request, "loans/search.html", {"q": q, "clients": clients, "loans": loans, "payments": payments}
    )


# -------------------------------------------------------------------- reports


@role_required(Role.RISK_MANAGER, Role.ADMIN)
def reports(request):
    summary = services.portfolio_summary()
    by_status = list(
        Loan.objects.values("status").annotate(n=Count("pk"), total=Sum("amount_kzt")).order_by("status")
    )
    labels = dict(Loan.Status.choices)
    max_n = max([r["n"] for r in by_status], default=1)
    for row in by_status:
        row["label"] = labels[row["status"]]
        row["width"] = int(row["n"] / max_n * 100)
    by_officer = list(
        Loan.objects.values("officer__full_name")
        .annotate(n=Count("pk"), total=Sum("amount_kzt"))
        .order_by("-total")
    )
    late_by_officer = list(
        LoanBalance.objects.filter(loan__status=Loan.Status.DISBURSED, days_past_due__gt=0)
        .values("loan__officer__full_name")
        .annotate(n=Count("pk"), late=Sum("overdue_amount"))
        .order_by("-late")
    )
    return render(
        request,
        "loans/reports.html",
        {"summary": summary, "by_status": by_status, "by_officer": by_officer, "late_by_officer": late_by_officer},
    )


# --------------------------------------------------------- admin-only: backup


@role_required(Role.ADMIN)
def backup_page(request):
    return render(request, "loans/backup.html", {"audit_rows": AuditLog.objects.select_related("user")[:15]})


@role_required(Role.ADMIN)
@require_POST
def backup_download(request):
    data = services.backup_json()
    name = "microfinance-backup-%s.json" % datetime.now().strftime("%Y%m%d-%H%M%S")
    response = HttpResponse(data, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    services.audit(request.user, "backup.download", detail=name)
    return response


@role_required(Role.ADMIN)
def audit_log(request):
    return render(
        request, "loans/audit_log.html", {"page": paginate(request, AuditLog.objects.select_related("user"), 25)}
    )
