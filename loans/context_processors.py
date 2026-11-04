from .models import Role
from .permissions import get_employee, get_role


def roles(request):
    """Gives every template the user's role, so the menu shows only what the role may use."""
    user = request.user
    if not user.is_authenticated:
        return {}
    role = get_role(user)
    staff = {Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.ADMIN}
    employee = get_employee(user)
    return {
        "role": role,
        "role_label": Role.LABELS.get(role, ""),
        "display_name": employee.full_name if employee else user.get_full_name() or user.username,
        "can_clients": role in staff,
        "can_loans": role in staff,
        "can_new_loan": role == Role.LOAN_OFFICER,
        "can_payments": role in staff | {Role.COLLECTOR},
        "can_import": role in {Role.COLLECTOR, Role.ADMIN},
        "can_collections": role in staff | {Role.COLLECTOR},
        "can_search": role in staff,
        "can_reports": role in {Role.RISK_MANAGER, Role.ADMIN},
        "is_admin_role": role == Role.ADMIN,
        "is_client_role": role == Role.CLIENT,
    }
