"""The loan officer assistant. A recommendation only: this call writes nothing but one audit line (only when the model is asked)."""
from django.utils import translation
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from ..review import service
from .permissions import STAFF


class AiReviewView(APIView):
    roles = STAFF

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        return Response(service.review(request.user, pk, (translation.get_language() or "en")[:2]))
