from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # clients
    path("clients/", views.client_list, name="client_list"),
    path("clients/new/", views.client_create, name="client_create"),
    path("clients/<int:pk>/", views.client_detail, name="client_detail"),
    # loans
    path("loans/", views.loan_list, name="loan_list"),
    path("loans/new/", views.loan_create, name="loan_create"),
    path("loans/<int:pk>/", views.loan_detail, name="loan_detail"),
    path("loans/<int:pk>/decide/", views.loan_decide, name="loan_decide"),
    path("loans/<int:pk>/disburse/", views.loan_disburse, name="loan_disburse"),
    path("loans/<int:pk>/restructure/", views.restructure_request, name="restructure_request"),
    path("restructure/<int:pk>/decide/", views.restructure_decide, name="restructure_decide"),
    # payments
    path("payments/", views.payment_list, name="payment_list"),
    path("payments/import/", views.payment_import, name="payment_import"),
    path("payments/unmatched/", views.unmatched_list, name="unmatched_list"),
    path("payments/unmatched/<int:pk>/resolve/", views.unmatched_resolve, name="unmatched_resolve"),
    path("payments/unmatched/<int:pk>/dismiss/", views.unmatched_dismiss, name="unmatched_dismiss"),
    # collections, search, reports
    path("collections/", views.collections, name="collections"),
    path("collections/export.csv", views.collections_csv, name="collections_csv"),
    path("search/", views.search, name="search"),
    path("reports/", views.reports, name="reports"),
    # admin role
    path("backup/", views.backup_page, name="backup_page"),
    path("backup/download/", views.backup_download, name="backup_download"),
    path("audit/", views.audit_log, name="audit_log"),
]
