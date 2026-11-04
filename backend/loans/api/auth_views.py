"""Login, logout and "who am I". Session cookie + CSRF."""
from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils import translation
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Role
from ..permissions import get_employee, get_role
from .errors import body
from .permissions import ALL_ROLES
from .serializers import LoginSerializer

STAFF = {Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN}


def menu_for(role):
    """The menu items this role may open. The React menu shows exactly these."""
    items = ["dashboard"]
    if role in STAFF:
        items += ["clients", "loans"]
    if role in STAFF | {Role.COLLECTOR}:
        items += ["payments"]
    if role in {Role.COLLECTOR, Role.ADMIN}:
        items += ["import", "unmatched"]
    if role in STAFF | {Role.COLLECTOR}:
        items += ["collections"]
    if role in STAFF:
        items += ["search"]
    if role in {Role.RISK_MANAGER, Role.ADMIN}:
        items += ["reports"]
    if role == Role.ADMIN:
        items += ["backup", "audit", "users", "products"]
    return items


def me_data(user):
    role = get_role(user)
    employee = get_employee(user)
    return {
        "username": user.username,
        "display_name": employee.full_name if employee else user.get_full_name() or user.username,
        "role": role,
        "language": translation.get_language(),
        "menu": menu_for(role),
        "can_new_loan": role == Role.LOAN_OFFICER,
        "can_new_client": role in (Role.LOAN_OFFICER, Role.ADMIN),
    }


class CsrfView(APIView):
    """Sets the csrftoken cookie. The React app calls it once at start."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=LoginSerializer, responses={200: dict})
    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(request, **data.validated_data)
        if user is None or get_role(user) is None:
            return Response(body(_("Wrong username or password."), "bad_credentials"), status=400)
        login(request, user)
        return Response(me_data(user))


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=204)


class MeView(APIView):
    roles = ALL_ROLES  # everyone who is logged in

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(me_data(request.user))
