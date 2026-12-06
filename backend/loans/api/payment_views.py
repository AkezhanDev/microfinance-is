"""Payments, bank import and the unmatched list."""
from django.db.models import Q
from django.utils import translation
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import bank_import, services
from ..models import Payment, Role, UnmatchedPayment
from ..permissions import get_role
from ..text_checks import as_id
from ..reconcile import service as reconcile
from . import present
from .helpers import paginate, text_param
from .permissions import BANK_ROLES, STAFF_OR_COLLECTOR
from .serializers import DismissSerializer, ImportSerializer, ResolveSerializer


class PaymentListView(APIView):
    roles = STAFF_OR_COLLECTOR

    @extend_schema(responses={200: dict})
    def get(self, request):
        q = text_param(request, "q")
        payments = Payment.objects.select_related("loan__client")
        # The collector does not see the client name (only the loan number), so cannot search by it either.
        with_client = get_role(request.user) != Role.COLLECTOR
        if q:
            cond = Q(bank_ref__icontains=q)
            number = as_id(q.lstrip("#№ "))
            if number:
                cond |= Q(loan_id=number)
            if with_client:
                cond |= Q(loan__client__full_name__icontains=q)
            payments = payments.filter(cond)
        return Response(paginate(request, payments, lambda rows: [present.payment(p, with_client) for p in rows]))


class PaymentImportView(APIView):
    roles = BANK_ROLES
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(request=ImportSerializer, responses={200: dict})
    def post(self, request):
        data = ImportSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        result = bank_import.import_payments_csv(data.validated_data["file"], request.user)
        return Response(present.import_result(result))


class UnmatchedListView(APIView):
    roles = BANK_ROLES

    @extend_schema(responses={200: dict})
    def get(self, request):
        items = UnmatchedPayment.objects.select_related("resolved_payment")
        if request.query_params.get("show", "open") == "open":
            items = items.filter(status=UnmatchedPayment.Status.OPEN)
        def shape(rows):
            found = reconcile.latest_results((u.pk for u in rows), language=(translation.get_language() or "en")[:2], show_names=reconcile.names_allowed(request.user))  # the last AI suggestion of each row, in one query
            return [present.unmatched(u, found.get(u.pk)) for u in rows]

        return Response(paginate(request, items, shape))


class UnmatchedResolveView(APIView):
    roles = BANK_ROLES

    @extend_schema(request=ResolveSerializer, responses={200: dict})
    def post(self, request, pk):
        data = ResolveSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        payment = services.resolve_unmatched(pk, data.validated_data["loan_id"], request.user)
        return Response({"payment_id": payment.pk, "loan_id": payment.loan_id})


class UnmatchedDismissView(APIView):
    roles = BANK_ROLES

    @extend_schema(request=DismissSerializer, responses={200: dict})
    def post(self, request, pk):
        data = DismissSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.dismiss_unmatched(pk, request.user, data.validated_data["note"])
        return Response({"id": pk, "status": UnmatchedPayment.Status.DISMISSED})
