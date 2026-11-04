from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import Client, Role
from . import present
from .helpers import paginate, text_param
from .permissions import STAFF
from .serializers import ClientSerializer


def search_clients(q):
    return Client.objects.filter(Q(full_name__icontains=q) | Q(iin__startswith=q) | Q(phone__contains=q))


class ClientListView(APIView):
    roles = {"GET": STAFF, "POST": (Role.LOAN_OFFICER, Role.ADMIN)}

    @extend_schema(responses={200: dict})
    def get(self, request):
        q = text_param(request, "q")
        clients = search_clients(q) if q else Client.objects.all()
        return Response(paginate(request, clients, lambda rows: [present.client_short(c) for c in rows]))

    @extend_schema(request=ClientSerializer, responses={201: dict})
    def post(self, request):
        data = ClientSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        client = data.save()
        services.audit(request.user, "client.create", client, client.full_name)
        return Response(present.client_full(client), status=201)


class ClientOptionsView(APIView):
    """All clients as (id, name) for the "new loan" form."""

    roles = STAFF

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response([{"id": c.pk, "full_name": c.full_name} for c in Client.objects.all()])


class ClientDetailView(APIView):
    roles = {"GET": STAFF, "PATCH": (Role.ADMIN,), "DELETE": (Role.ADMIN,)}

    @extend_schema(responses={200: dict})
    def get(self, request, pk):
        client = get_object_or_404(Client, pk=pk)
        loans = client.loans.select_related("client", "product")
        return Response({**present.client_full(client), "loans": present.loan_rows(loans)})

    @extend_schema(request=ClientSerializer, responses={200: dict})
    def patch(self, request, pk):
        client = get_object_or_404(Client, pk=pk)
        data = ClientSerializer(client, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        client = data.save()
        services.audit(request.user, "client.update", client, client.full_name)
        return Response(present.client_full(client))

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        client = get_object_or_404(Client, pk=pk)
        name = client.full_name
        with transaction.atomic():  # the database may refuse (loans use this client)
            client.delete()
        services.audit(request.user, "client.delete", None, name)
        return Response(status=204)
