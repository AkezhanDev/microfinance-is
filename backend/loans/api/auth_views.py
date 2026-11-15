"""Login, logout and "who am I". Session cookie + CSRF."""
import hashlib
import logging

from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.middleware.csrf import get_token
from django.utils import translation
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import Role
from ..permissions import get_employee, get_role
from .client_ip import client_ip, forwarded_for_header
from .errors import body
from .permissions import ALL_ROLES
from .serializers import ChangePasswordSerializer, LoginSerializer

STAFF = {Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN}

# Protection against password guessing, two rules:
# 1. Per username: after 5 wrong passwords in a row the login is blocked for 5 minutes. The count is
#    kept per username text (also for names that do not exist, so nobody can find out which usernames
#    are real). A good login resets it.
# 2. Per IP: after LOGIN_IP_LIMIT wrong passwords (any usernames) from one IP in 5 minutes the login is
#    blocked for that IP. A good login does not reset it. This stops a robot that tries many usernames.
MAX_WRONG_LOGINS = 5
LOCK_SECONDS = 5 * 60

security_log = logging.getLogger("loans.security")


def _wrong_login_key(username):
    return "wrong_logins:" + hashlib.sha256(username.strip().lower().encode()).hexdigest()


def _wrong_ip_key(ip):
    return "wrong_ip:" + hashlib.sha256(ip.encode()).hexdigest()


def _too_many(request, rule, ip, what="login"):
    """The 429 answer. One log line tells which rule blocked (never the username or the password)."""
    security_log.warning(
        "%s blocked by the %s rule: ip=%s x_forwarded_for=%r", what, rule, ip, forwarded_for_header(request)
    )
    return Response(
        body(_("Too many wrong attempts. Login is blocked for 5 minutes."), "too_many_attempts"),
        status=429,
    )


def menu_for(role):
    """The menu items this role may open. The React menu shows exactly these."""
    items = ["dashboard"]
    if role == Role.CLIENT:
        items += ["trust"]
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
        ip = client_ip(request)
        # No IP (or the rule is off with LOGIN_IP_LIMIT=0): only the username rule works.
        ip_key = _wrong_ip_key(ip) if ip and settings.LOGIN_IP_LIMIT > 0 else None
        wrong_from_ip = cache.get(ip_key, 0) if ip_key else 0
        # Blocked: the password is not even checked, and the block is not extended.
        if wrong >= MAX_WRONG_LOGINS:
            return _too_many(request, "username", ip)
        if ip_key and wrong_from_ip >= settings.LOGIN_IP_LIMIT:
            return _too_many(request, "ip", ip)
        user = authenticate(request, **data.validated_data)
        if user is None or get_role(user) is None:
            cache.set(key, wrong + 1, LOCK_SECONDS)  # the block ends 5 minutes after the last wrong try
            if ip_key:
                cache.set(ip_key, wrong_from_ip + 1, LOCK_SECONDS)
            if wrong + 1 >= MAX_WRONG_LOGINS:
                return _too_many(request, "username", ip)
            if ip_key and wrong_from_ip + 1 >= settings.LOGIN_IP_LIMIT:
                return _too_many(request, "ip", ip)
            return Response(body(_("Wrong username or password."), "bad_credentials"), status=400)
        cache.delete(key)  # only the username counter: the IP counter is not reset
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


class ChangePasswordView(APIView):
    """Change my own password. A wrong current password counts in the same counter as a wrong login."""

    roles = ALL_ROLES

    @extend_schema(request=ChangePasswordSerializer, responses={200: dict})
    def post(self, request):
        data = ChangePasswordSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        d = data.validated_data
        user = request.user
        key = _wrong_login_key(user.username)
        wrong = cache.get(key, 0)
        if wrong >= MAX_WRONG_LOGINS:
            return _too_many(request, "username", client_ip(request), "change-password")
        if not user.check_password(d["current_password"]):
            cache.set(key, wrong + 1, LOCK_SECONDS)
            if wrong + 1 >= MAX_WRONG_LOGINS:
                return _too_many(request, "username", client_ip(request), "change-password")
            text = _("The current password is wrong.")
            return Response(body(text, "wrong_password", {"current_password": text}), status=400)
        if d["new_password"] == d["current_password"]:
            raise ValidationError({"new_password": [_("The new password must be different from the current one.")]})
        if d["new_password"] != d["repeat"]:
            raise ValidationError({"repeat": [_("The two new passwords are not the same.")]})
        try:
            validate_password(d["new_password"], user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": [" ".join(exc.messages)]})
        user.set_password(d["new_password"])
        user.save(update_fields=["password"])
        update_session_auth_hash(request, user)  # stay logged in
        cache.delete(key)
        services.audit(user, "user.password_change", user, user.username)  # never the password
        return Response({"detail": _("Your password was changed.")})
