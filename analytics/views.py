from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from incidents.models import Incident
from .clustering import run_clustering, describe
from .models import DatasetVersion
from .snapshot import make_snapshot


@login_required
def campaigns(request):
    if request.method == "POST":
        run_clustering()
        return redirect("campaigns")
    clusters = {}
    for i in Incident.objects.exclude(cluster_id=None):
        clusters.setdefault(i.cluster_id, []).append(i)
    return render(request, "analytics/campaigns.html", {"clusters": describe(clusters)})


@login_required
def datasets(request):
    if request.method == "POST" and request.user.is_staff:
        make_snapshot(request.user.username)
        return redirect("datasets")
    return render(request, "analytics/datasets.html", {"versions": DatasetVersion.objects.all()})
