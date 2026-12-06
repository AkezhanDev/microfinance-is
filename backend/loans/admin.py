"""Django admin = the Admin role's tool for CRUD (create, read, update, delete).

Clients, products and users (with their role) can be fully managed.
Money records (decisions, installments, payments, audit log) are read-only here:
they change only through the business workflow.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied

from .models import (
    AuditLog,
    Client,
    Employee,
    Installment,
    Loan,
    LoanChange,
    LoanDecision,
    LoanProduct,
    Payment,
    UnmatchedPayment,
)

admin.site.site_header = "Microfinance IS - Admin"
admin.site.site_title = "Microfinance IS"


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class EmployeeInline(admin.StackedInline):
    model = Employee
    can_delete = False
    extra = 1
    max_num = 1


class UserAdmin(DjangoUserAdmin):
    inlines = [EmployeeInline]
    list_display = ("username", "first_name", "last_name", "is_active", "get_role")

    # The same guards as the API (UserDetailView): an admin cannot delete, lock or demote their own account.
    # Otherwise the only admin could remove themselves and nobody could log in as admin again
    # (the free server has no shell for createsuperuser).
    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.pk == request.user.pk:
            return False
        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if change and obj.pk == request.user.pk and (not obj.is_active or not obj.is_superuser or not obj.is_staff):
            raise PermissionDenied("You cannot lock your own account or take away your own admin rights.")
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        if formset.model is Employee and form.instance.pk == request.user.pk:
            if formset.deleted_forms:
                raise PermissionDenied("You cannot remove your own role.")
            for employee_form in formset.forms:
                if employee_form.has_changed() and "role" in employee_form.changed_data:
                    raise PermissionDenied("You cannot change your own role.")
        super().save_formset(request, form, formset, change)

    @admin.display(description="Role")
    def get_role(self, obj):
        employee = getattr(obj, "employee", None)
        return employee.get_role_display() if employee else ("Client" if hasattr(obj, "client_profile") else "-")


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("client_id", "full_name", "phone", "city", "monthly_income_kzt")
    search_fields = ("full_name", "iin", "phone")


@admin.register(LoanProduct)
class LoanProductAdmin(admin.ModelAdmin):
    list_display = ("name", "rate_percent", "min_amount_kzt", "max_amount_kzt", "early_repayment_fee_percent", "is_active")


@admin.register(Loan)
class LoanAdmin(ReadOnlyAdmin):
    list_display = ("loan_id", "client", "amount_kzt", "term_months", "status", "officer")
    list_filter = ("status",)
    search_fields = ("client__full_name",)


@admin.register(LoanDecision)
class LoanDecisionAdmin(ReadOnlyAdmin):
    list_display = ("decision_id", "loan", "employee", "decision", "decided_at")


@admin.register(Installment)
class InstallmentAdmin(ReadOnlyAdmin):
    list_display = ("installment_id", "loan", "number", "due_date", "amount_due_kzt", "paid_kzt", "status")
    list_filter = ("status",)


@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ("payment_id", "loan", "amount_kzt", "paid_at", "bank_ref")
    search_fields = ("bank_ref",)


@admin.register(UnmatchedPayment)
class UnmatchedPaymentAdmin(ReadOnlyAdmin):
    list_display = ("unmatched_id", "bank_ref", "reason", "status", "created_at")


@admin.register(LoanChange)
class LoanChangeAdmin(ReadOnlyAdmin):
    list_display = ("change_id", "loan", "status", "requested_by", "decided_by", "new_term_months")


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "user", "action", "object_type", "object_id", "detail")
