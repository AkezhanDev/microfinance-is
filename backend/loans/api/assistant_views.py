"""The chat assistant. Read-only: no tool writes, nothing is saved (the history stays in the browser)."""
from django.utils import translation
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from ..assistant import service
from ..models import Role
from .permissions import STAFF


class TurnSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "assistant"])
    content = serializers.CharField(max_length=1000, allow_blank=True)


class ChatSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=500, trim_whitespace=True)
    history = TurnSerializer(many=True, required=False, max_length=12)


class ChatView(APIView):
    roles = (*STAFF, Role.CLIENT)  # a collector sees the late list only, so the chat is not for that role

    @extend_schema(request=ChatSerializer, responses={200: dict})
    def post(self, request):
        data = ChatSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        language = (translation.get_language() or "en")[:2]
        return Response(service.chat(request.user, data.validated_data["message"], data.validated_data.get("history", []), language))
