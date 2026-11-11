"""Login, logout and "who am I". Session cookie + CSRF."""
import hashlib

from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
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

# Protection against password guessing: after 5 wrong passwords in a row the login is
# blocked for 5 minutes. The count is kept per username text (also for names that do not exist,
# so nobody can find out which usernames are real).
MAX_WRONG_LOGINS = 5
LOCK_SECONDS = 5 * 60


def _wrong_login_key(username):
    return "wrong_logins:" + hashlib.sha256(username.strip().lower().encode()).hexdigest()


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
        key = _wrong_login_key(data.validated_data["username"])
        wrong = cache.get(key, 0)
        too_many = Response(
            body(_("Too many wrong attempts. Login is blocked for 5 minutes."), "too_many_attempts"),
            status=429,
        )
        if wrong >= MAX_WRONG_LOGINS:
            return too_many  # blocked: the password is not even checked, and the block is not extended
        user = authenticate(request, **data.validated_data)
        if user is None or get_role(user) is None:
            cache.set(key, wrong + 1, LOCK_SECONDS)  # the block ends 5 minutes after the last wrong try
            if wrong + 1 >= MAX_WRONG_LOGINS:
                return too_many
            return Response(body(_("Wrong username or password."), "bad_credentials"), status=400)
        cache.delete(key)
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
