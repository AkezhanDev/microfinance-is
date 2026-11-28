"""AI suggestions for unmatched bank rows. They only suggest: a person applies one with the normal "resolve"."""
import time

from django.shortcuts import get_object_or_404
from django.utils import translation
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import Throttled
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AiReconcileRun, Role, UnmatchedPayment
from ..reconcile import config, service, summary
from .helpers import paginate, text_param
from .permissions import BANK_ROLES


class SuggestSerializer(serializers.Serializer):
    force = serializers.BooleanField(required=False, default=False)


def language_of(request):
    return (translation.get_language() or "en")[:2]


class AiSuggestView(APIView):
    roles = {"GET": BANK_ROLES, "POST": BANK_ROLES}

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        """The last saved suggestion. This call never asks a model."""
        row = get_object_or_404(UnmatchedPayment, pk=pk)
        run = service.latest(row)
        return Response({"suggestion": service.payload(run, cached=True, language=language_of(request), show_names=service.names_allowed(request.user)) if run else None})

    @extend_schema(request=SuggestSerializer, responses={200: dict})
    def post(self, request, pk):
        data = SuggestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        result = service.suggest(request.user, pk, language_of(request), force=data.validated_data["force"])
        return Response({"suggestion": result})


class AiSuggestBatchView(APIView):
    """The first open rows that have no suggestion yet (at most 5), one after the other.

    It stops when the daily budget is used, when the hourly limit is reached, or when the time for one request is used
    (the first row is always done).
    """

    roles = BANK_ROLES

    @extend_schema(request=None, responses={200: dict})
    def post(self, request):
        rows = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN, ai_runs__isnull=True)
        results, stopped, started = {}, "", time.monotonic()
        for row in rows.order_by("-created_at", "-pk")[:config.batch_limit()]:
            if results and time.monotonic() - started >= config.batch_seconds():
                stopped = "time"
                break
            try:
                result = service.suggest(request.user, row.pk, language_of(request))
            except Throttled:
                if not results:
                    raise
                stopped = "limit"  # the hourly limit came in the middle: keep what was done
                break
            results[row.pk] = result
            if result["fallback_reason"] == "budget":
                stopped = "budget"
                break
        return Response({"suggestions": results, "stopped": stopped})


class AiSummaryView(APIView):
    """Numbers for the tiles above the Unmatched list: open rows, verdicts, sources, the last 24 hours."""

    roles = BANK_ROLES

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(summary.summary())


class AiRunsView(APIView):
    """The log of the runs, newest first, for the admin: pages of 15, filters `verdict` and `source`. No prompts, no answers."""

    roles = (Role.ADMIN,)

    @extend_schema(responses={200: dict})
    def get(self, request):
        runs = AiReconcileRun.objects.select_related("created_by", "unmatched").order_by("-created_at", "-run_id")
        runs = summary.filter_runs(runs, text_param(request, "verdict"), text_param(request, "source"))
        return Response(paginate(request, runs, lambda rows: [summary.run_row(r) for r in rows]))
