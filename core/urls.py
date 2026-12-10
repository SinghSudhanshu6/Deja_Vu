from django.urls import path
from . import views
urlpatterns = [
    path("", views.home, name="home"),                      # public landing page
    path("dashboard/", views.dashboard, name="dashboard"),  # login required
    path("kill-switch/", views.toggle_kill_switch, name="kill_switch"),
    path("audit/", views.audit_view, name="audit"),
]
