from django.urls import path
from . import views
urlpatterns = [
    path("", views.playbook_list, name="playbook_list"),
    path("run/<int:pb_id>/<int:inc_id>/", views.run_view, name="playbook_run"),
    path("rollback/<int:run_id>/", views.rollback_view, name="playbook_rollback"),
    path("signoff/<int:pb_id>/", views.signoff, name="playbook_signoff"),
]
