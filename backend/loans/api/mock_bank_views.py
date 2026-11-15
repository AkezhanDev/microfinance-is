"""Demo bank endpoints (client only, own loans only). All answer 404 when MOCK_BANK_ENABLED is off."""
from django.conf import settings
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import mock_bank
from ..models import Loan, PaymentIntent, Role
from .helpers import local_iso, m
from .serializers import PayIntentSerializer


def intent_data(intent):
    status = intent.status
    if status == PaymentIntent.Status.PENDING and intent.expires_at <= timezone.now():
        status = PaymentIntent.Status.EXPIRED  # shown as expired, the row is closed at the next confirm
    loan = intent.loan
    return {
        "code": intent.code,
        "kind": intent.kind,
        "status": status,
        "amount_kzt": m(intent.amount_kzt),
        "expires_at": local_iso(intent.expires_at),
        "paid_at": local_iso(intent.paid_at),
        "loan": {"id": loan.pk, "product": loan.product.name, "client_name": loan.client.full_name},
    }


def _enabled():
    if not settings.MOCK_BANK_ENABLED:
        raise Http404


def _deny():
    raise PermissionDenied(_("Your role has no access to this page."))


def own_intent(request, code):
    intent = get_object_or_404(PaymentIntent.objects.select_related("loan__client", "loan__product"), code=code)
    if intent.loan.client.user_id != request.user.pk:
        _deny()
    return intent


class PayIntentView(APIView):
    roles = (Role.CLIENT,)

    @extend_schema(request=PayIntentSerializer, responses={200: dict})
    def post(self, request, pk):
        _enabled()
        loan = get_object_or_404(Loan.objects.select_related("client"), pk=pk)
        if loan.client.user_id != request.user.pk:
            _deny()
        data = PayIntentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        intent = mock_bank.create_intent(loan.pk, data.validated_data["kind"], request.user)
        return Response(intent_data(PaymentIntent.objects.select_related("loan__client", "loan__product").get(pk=intent.pk)))


class MockBankView(APIView):
    roles = (Role.CLIENT,)

    @extend_schema(responses={200: dict})
    def get(self, request, code):
        _enabled()
        return Response(intent_data(own_intent(request, code)))


class MockBankConfirmView(APIView):
    roles = (Role.CLIENT,)

    @extend_schema(request=None, responses={200: dict})
    def post(self, request, code):
        _enabled()
        own_intent(request, code)
        intent, reason = mock_bank.confirm_intent(code, request.user)
        intent = PaymentIntent.objects.select_related("loan__client", "loan__product").get(pk=intent.pk)
        return Response({**intent_data(intent), "result": "paid" if not reason else "expired", "reason": reason})


class MockBankCancelView(APIView):
    roles = (Role.CLIENT,)

    @extend_schema(request=None, responses={200: dict})
    def post(self, request, code):
        _enabled()
        own_intent(request, code)
        intent = mock_bank.cancel_intent(code)
        return Response(intent_data(PaymentIntent.objects.select_related("loan__client", "loan__product").get(pk=intent.pk)))
