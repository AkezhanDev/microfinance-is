"""Trust ladder endpoints. The client sees only its own ladder; staff may open any client."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils.translation import gettext as _

from .. import trust
from ..models import Client, Role
from ..permissions import get_client
from ..text_checks import as_int
from .helpers import m
from .permissions import STAFF


def trust_data(summary):
    """Money as text, like everywhere in the API."""
    def step(s):
        return {**s, "limit_kzt": m(s["limit_kzt"])}
    return {
        **summary,
        "limit_kzt": m(summary["limit_kzt"]),
        "next": step(summary["next"]) if summary["next"] else None,
        "ladder": [step(s) for s in summary["ladder"]],
    }


def extra_param(request):
    """?extra=0..4 : "what if I close this many more loans on time"."""
    extra = as_int(request.query_params.get("extra", "0"))
    if extra is None or extra > trust.MAX_LEVEL:
        raise ValidationError({"extra": _("Enter a number from 0 to 4.")})
    return extra


class MyTrustView(APIView):
    roles = (Role.CLIENT,)

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(trust_data(trust.trust_summary(get_client(request.user), extra_param(request))))


class ClientTrustView(APIView):
    roles = STAFF

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        client = get_object_or_404(Client, pk=pk)
        return Response(trust_data(trust.trust_summary(client)))
