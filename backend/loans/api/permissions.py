"""One permission class for the whole API.

A view lists the roles it allows in `roles`:
    roles = (Role.ADMIN,)                           # same for every method
    roles = {"GET": STAFF, "POST": (Role.ADMIN,)}   # per method
A view without `roles` is closed for everyone.
"""
from django.utils.translation import gettext_lazy as _
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.permissions import BasePermission

from ..models import Role
from ..permissions import get_role

STAFF = (Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN)
DECIDERS = (Role.LOAN_OFFICER, Role.RISK_MANAGER)
STAFF_OR_COLLECTOR = (*STAFF, Role.COLLECTOR)
ALL_ROLES = (*STAFF, Role.COLLECTOR, Role.CLIENT)
BANK_ROLES = (Role.COLLECTOR, Role.ADMIN)


class HasRole(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            raise NotAuthenticated()
        roles = getattr(view, "roles", ())
        if isinstance(roles, dict):
            method = "GET" if request.method == "HEAD" else request.method
            if method not in roles:
                if hasattr(view, method.lower()):
                    raise PermissionDenied(_("Your role has no access to this page."))
                return True  # the view has no such method: DRF answers 405
            roles = roles[method]
        if get_role(request.user) in roles:
            return True
        raise PermissionDenied(_("Your role has no access to this page."))


class CsrfSessionAuthentication(SessionAuthentication):
    """Session cookie + CSRF check, with a translated error."""

    def enforce_csrf(self, request):
        try:
            super().enforce_csrf(request)
        except PermissionDenied:
            raise PermissionDenied(
                _("Your session is not valid. Reload the page and try again."), code="csrf_failed"
            )
