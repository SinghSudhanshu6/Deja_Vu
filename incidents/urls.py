from django.urls import path
from . import views
urlpatterns = [
    path("", views.incident_list, name="incident_list"),
    path("new/", views.incident_create, name="incident_create"),
    path("import/", views.import_csv, name="import_csv"),
    path("<int:pk>/", views.incident_detail, name="incident_detail"),
    path("<int:pk>/close/", views.incident_close, name="incident_close"),
    path("<int:pk>/compare/<int:other>/", views.compare, name="compare"),
    path("rec/<int:rec_id>/feedback/", views.rec_feedback, name="rec_feedback"),
    path("<int:pk>/approve-training/", views.approve_training, name="approve_training"),
    path("prevention/<int:task_id>/done/", views.prevention_done, name="prevention_done"),
    path("prevention/", views.prevention_list, name="prevention_list"),
]
