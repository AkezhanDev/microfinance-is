"""Who is who, and who may open which page (access control)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied

from .models import Role


def get_employee(user):
    try:
        return user.employee
    except (ObjectDoesNotExist, AttributeError):
        return None


def get_client(user):
    try:
        return user.client_profile
    except (ObjectDoesNotExist, AttributeError):
        return None


def get_role(user):
    if not user.is_authenticated:
        return None
    employee = get_employee(user)
    if employee:
        return employee.role
    if get_client(user):
        return Role.CLIENT
    if user.is_superuser:  # a superuser created with "createsuperuser"
        return Role.ADMIN
    return None


def role_required(*roles):
    """Allow a page only for the listed roles. Everyone else gets 403."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if get_role(request.user) not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator
