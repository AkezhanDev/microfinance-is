"""Who is who (access control). The API checks the role in loans/api/permissions.py."""
from django.core.exceptions import ObjectDoesNotExist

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
