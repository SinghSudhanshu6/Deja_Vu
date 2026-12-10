from django.contrib import admin
from django.contrib.auth import views as auth_views
from core.auth_views import RoleLoginView
from django.urls import path, include
urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", RoleLoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("core.urls")),
    path("incidents/", include("incidents.urls")),
    path("playbooks/", include("playbooks.urls")),
    path("analytics/", include("analytics.urls")),
]
