"""Admin role: backup, audit log, users, products."""
from datetime import datetime

from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import AuditLog, Employee, LoanProduct, Role
from . import present
from .helpers import paginate
from .permissions import STAFF
from .serializers import ProductSerializer, UserSerializer

ADMIN = (Role.ADMIN,)
User = get_user_model()


class BackupInfoView(APIView):
    roles = ADMIN

    @extend_schema(responses={200: dict})
    def get(self, request):
        rows = AuditLog.objects.select_related("user")[:15]
        last = AuditLog.objects.filter(action="backup.download").select_related("user").first()  # newest first (model ordering)
        return Response({"audit_rows": [present.audit_row(a) for a in rows],
                         "last_backup": present.audit_row(last) if last else None})


class BackupDownloadView(APIView):
    roles = ADMIN

    @extend_schema(request=None, responses={(200, "application/json"): bytes})
    def post(self, request):
        data = services.backup_json()
        name = "microfinance-backup-%s.json" % datetime.now().strftime("%Y%m%d-%H%M%S")
        response = HttpResponse(data, content_type="application/json; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        services.audit(request.user, "backup.download", detail=name)
        return response


class AuditLogView(APIView):
    roles = ADMIN

    @extend_schema(responses={200: dict})
    def get(self, request):
        rows = AuditLog.objects.select_related("user")
        return Response(paginate(request, rows, lambda items: [present.audit_row(a) for a in items], 25))


class ProductListView(APIView):
    # Officers and the risk manager need the active products for the loan form.
    roles = {"GET": STAFF, "POST": ADMIN}

    @extend_schema(responses={200: dict})
    def get(self, request):
        products = LoanProduct.objects.all()
        if request.query_params.get("active") == "1":
            products = products.filter(is_active=True)
        return Response([present.product(p) for p in products])

    @extend_schema(request=ProductSerializer, responses={201: dict})
    def post(self, request):
        data = ProductSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        product = data.save()
        services.audit(request.user, "product.create", product, product.name)
        return Response(present.product(product), status=201)


class ProductDetailView(APIView):
    roles = {"PATCH": ADMIN, "DELETE": ADMIN}

    @extend_schema(request=ProductSerializer, responses={200: dict})
    def patch(self, request, pk):
        product = get_object_or_404(LoanProduct, pk=pk)
        data = ProductSerializer(product, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        product = data.save()
        services.audit(request.user, "product.update", product, product.name)
        return Response(present.product(product))

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        product = get_object_or_404(LoanProduct, pk=pk)
        name = product.name
        with transaction.atomic():  # the database may refuse (loans use this product)
            product.delete()
        services.audit(request.user, "product.delete", None, name)
        return Response(status=204)


class UserListView(APIView):
    roles = ADMIN

    @extend_schema(responses={200: dict})
    def get(self, request):
        users = User.objects.select_related("employee", "client_profile").order_by("username")
        return Response([present.user_row(u) for u in users])

    @extend_schema(request=UserSerializer, responses={201: dict})
    def post(self, request):
        data = UserSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        d = data.validated_data
        with transaction.atomic():
            user = User.objects.create_user(username=d["username"], password=d["password"], is_active=d["is_active"])
            Employee.objects.create(user=user, full_name=d["full_name"], role=d["role"])
        services.audit(request.user, "user.create", user, f"{user.username} ({d['role']})")
        user.refresh_from_db()
        return Response(present.user_row(user), status=201)


class UserDetailView(APIView):
    roles = ADMIN

    def _employee_user(self, pk):
        user = get_object_or_404(User.objects.select_related("employee"), pk=pk)
        if not hasattr(user, "employee"):
            raise PermissionDenied(_("Only employees can be edited here."))
        return user

    @extend_schema(request=UserSerializer, responses={200: dict})
    def patch(self, request, pk):
        user = self._employee_user(pk)
        data = UserSerializer(user, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        d = data.validated_data
        if user.pk == request.user.pk and (d.get("role", user.employee.role) != user.employee.role
                                           or d.get("is_active") is False):
            raise PermissionDenied(_("You cannot change your own role or lock your own account."))
        with transaction.atomic():
            if "username" in d:
                user.username = d["username"]
            if "is_active" in d:
                user.is_active = d["is_active"]
            if d.get("password"):
                user.set_password(d["password"])
            user.save()
            user.employee.full_name = d.get("full_name", user.employee.full_name)
            user.employee.role = d.get("role", user.employee.role)
            user.employee.save()  # also updates the Django admin rights of the user
        services.audit(request.user, "user.update", user, f"{user.username} ({user.employee.role})")
        user.refresh_from_db()
        return Response(present.user_row(user))

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        user = self._employee_user(pk)  # a client login is not deleted here: the client could never log in again
        if user.pk == request.user.pk:
            raise PermissionDenied(_("You cannot delete your own account."))
        name = user.username
        with transaction.atomic():  # the database may refuse (this person created loans)
            user.delete()
        services.audit(request.user, "user.delete", None, name)
        return Response(status=204)
