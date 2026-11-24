from django.contrib import admin
from django.urls import include, path

from loans.api.login_counters import guarded_admin_login

urlpatterns = [
    path("admin/login/", guarded_admin_login),  # the same wrong-password limit as the API login
    path("admin/", admin.site.urls),
    path("api/", include("loans.api.urls")),
]
