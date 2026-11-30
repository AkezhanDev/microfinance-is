from django.urls import path
from . import schema  # noqa: F401  (registers the Swagger login scheme)
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from . import admin_views as a
from . import assistant_views as asv
from . import auth_views as auth
from . import client_views as c
from . import dashboard_views as d
from . import loan_views as lv
from . import mock_bank_views as mb
from . import payment_views as p
from . import reconcile_views as rc
from . import report_views as r
from . import review_views as rv
from . import trust_views as t

urlpatterns = [
    path("auth/csrf/", auth.CsrfView.as_view()),
    path("auth/login/", auth.LoginView.as_view()),
    path("auth/logout/", auth.LogoutView.as_view()),
    path("auth/me/", auth.MeView.as_view()),
    path("auth/change-password/", auth.ChangePasswordView.as_view()),
    path("dashboard/", d.DashboardView.as_view()),
    path("clients/", c.ClientListView.as_view()),
    path("clients/options/", c.ClientOptionsView.as_view()),
    path("clients/<int:pk>/", c.ClientDetailView.as_view()),
    path("clients/<int:pk>/trust/", t.ClientTrustView.as_view()),
    path("my/trust/", t.MyTrustView.as_view()),
    path("loans/", lv.LoanListView.as_view()),
    path("loans/<int:pk>/", lv.LoanDetailView.as_view()),
    path("assistant/chat/", asv.ChatView.as_view()),
    path("loans/<int:pk>/decide/", lv.LoanDecideView.as_view()),
    path("loans/<int:pk>/ai-review/", rv.AiReviewView.as_view()),
    path("loans/<int:pk>/disburse/", lv.LoanDisburseView.as_view()),
    path("loans/<int:pk>/restructure/", lv.RestructureRequestView.as_view()),
    path("loans/<int:pk>/close-early/", lv.CloseEarlyView.as_view()),
    path("loans/<int:pk>/pay-intent/", mb.PayIntentView.as_view()),
    path("mock-bank/<str:code>/", mb.MockBankView.as_view()),
    path("mock-bank/<str:code>/confirm/", mb.MockBankConfirmView.as_view()),
    path("mock-bank/<str:code>/cancel/", mb.MockBankCancelView.as_view()),
    path("restructure/<int:pk>/decide/", lv.RestructureDecideView.as_view()),
    path("payments/", p.PaymentListView.as_view()),
    path("payments/import/", p.PaymentImportView.as_view()),
    path("payments/unmatched/", p.UnmatchedListView.as_view()),
    path("payments/unmatched/<int:pk>/resolve/", p.UnmatchedResolveView.as_view()),
    path("payments/unmatched/<int:pk>/dismiss/", p.UnmatchedDismissView.as_view()),
    path("payments/unmatched/<int:pk>/ai-suggest/", rc.AiSuggestView.as_view()),
    path("payments/unmatched/ai-summary/", rc.AiSummaryView.as_view()),
    path("payments/unmatched/ai-suggest-batch/", rc.AiSuggestBatchView.as_view()),
    path("ai-runs/", rc.AiRunsView.as_view()),
    path("collections/", r.CollectionsView.as_view()),
    path("collections/export.csv", r.CollectionsCsvView.as_view()),
    path("search/", r.SearchView.as_view()),
    path("reports/", r.ReportsView.as_view()),
    path("backup/", a.BackupInfoView.as_view()),
    path("backup/download/", a.BackupDownloadView.as_view()),
    path("audit/", a.AuditLogView.as_view()),
    path("products/", a.ProductListView.as_view()),
    path("products/<int:pk>/", a.ProductDetailView.as_view()),
    path("users/", a.UserListView.as_view()),
    path("users/<int:pk>/", a.UserDetailView.as_view()),
    # Swagger
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]
