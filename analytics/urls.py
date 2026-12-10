from django.urls import path
from . import views
urlpatterns = [
    path("campaigns/", views.campaigns, name="campaigns"),
    path("datasets/", views.datasets, name="datasets"),
]
