import csv, io
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from core.models import audit
from similarity.engine import find_matches
from similarity.calibration import calibrate
from playbooks.models import Playbook
from playbooks.services import auto_run_tier1, auto_handle, build_guide
from .forms import IncidentForm, CloseForm
from .models import Incident, Outcome, PreventionTask, Recommendation


@login_required
def incident_list(request):
    qs = Incident.objects.all()
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    return render(request, "incidents/list.html", {"incidents": qs[:200]})


@login_required
def incident_create(request):
    form = IncidentForm(request.POST or None)
    if form.is_valid():
        inc = form.save(commit=False)
        inc.created_by = request.user
        inc.save()
        audit(request.user, "incident_created", inc)
        auto_run_tier1(inc)
        return redirect("incident_detail", pk=inc.pk)
    return render(request, "incidents/form.html", {"form": form, "title": "New incident"})


@login_required
def incident_detail(request, pk):
    inc = get_object_or_404(Incident, pk=pk)
    recs = list(inc.recommendations.select_related("matched", "matched__outcome").order_by("-score"))
    if not recs and inc.status == "open":
        for m in find_matches(inc, k=5):
            recs.append(Recommendation.objects.create(
                incident=inc, matched=m["incident"], score=m["score"],
                reasons=m["reasons"], differences=m["differences"], warnings=m["warnings"]))
    for r in recs:
        r.conf = calibrate(r.score)
    handling = None
    if inc.status == "open" and recs:
        key = f"handled_{inc.pk}"
        if not inc.runs.filter(reason__startswith="auto: match").exists() and not request.session.get(key):
            handling = auto_handle(inc, recs)
            request.session[key] = True
        top = recs[0].score
        thr = settings.IM["AUTO_THRESHOLD"]
        handling = handling or {"mode": "auto" if top >= thr else "guide", "ran": [], "pending": []}
        handling["top"], handling["thr"] = round(top * 100), round(thr * 100)
        handling["guide"] = build_guide(recs) if top < thr else None
    playbooks = Playbook.objects.filter(incident_type=inc.incident_type)
    return render(request, "incidents/detail.html", {
        "inc": inc, "recs": recs, "playbooks": playbooks, "handling": handling,
        "runs": inc.runs.select_related("playbook").order_by("-created_at")})


@login_required
def compare(request, pk, other):
    a, b = get_object_or_404(Incident, pk=pk), get_object_or_404(Incident, pk=other)
    rec = Recommendation.objects.filter(incident=a, matched=b).first()
    if rec and request.method == "GET":
        request.session[f"viewed_diff_{a.pk}"] = True   # anti-automation-bias: diff panel opened
    return render(request, "incidents/compare.html", {"a": a, "b": b, "rec": rec})


@require_POST
@login_required
def rec_feedback(request, rec_id):
    rec = get_object_or_404(Recommendation, pk=rec_id)
    rec.accepted = request.POST.get("accepted") == "1"
    h = request.POST.get("helpful")
    rec.helpful = {"1": True, "0": False}.get(h)
    rec.rated_by = request.user
    rec.save()
    audit(request.user, "recommendation_feedback", rec.incident,
          f"rec={rec.pk} accepted={rec.accepted} helpful={rec.helpful}")
    return redirect("incident_detail", pk=rec.incident_id)


@login_required
def incident_close(request, pk):
    inc = get_object_or_404(Incident, pk=pk, status="open")
    form = CloseForm(request.POST or None)
    if form.is_valid():
        out = form.save(commit=False)
        out.incident, out.closed_by = inc, request.user
        out.save()
        PreventionTask.objects.create(
            incident=inc, description=form.cleaned_data["prevention_step"],
            owner=form.cleaned_data["prevention_owner"], due_date=form.cleaned_data["prevention_due"])
        inc.status, inc.closed_at = "closed", timezone.now()
        inc.save()
        audit(request.user, "incident_closed", inc, out.verdict)
        messages.success(request, "Closed. It is searchable now but needs a second reviewer before training.")
        return redirect("incident_detail", pk=pk)
    return render(request, "incidents/form.html", {"form": form, "title": f"Close {inc}"})


@require_POST
@login_required
def approve_training(request, pk):
    out = get_object_or_404(Outcome, incident_id=pk)
    if out.closed_by_id == request.user.id:
        messages.error(request, "Quality gate: a different analyst must approve this case.")
    else:
        out.approved_for_training, out.reviewed_by = True, request.user
        out.save()
        audit(request.user, "approved_for_training", out.incident)
        messages.success(request, "Approved for training.")
    return redirect("incident_detail", pk=pk)


@login_required
def prevention_list(request):
    return render(request, "incidents/prevention.html",
                  {"tasks": PreventionTask.objects.select_related("incident").order_by("done", "due_date")})


@require_POST
@login_required
def prevention_done(request, task_id):
    t = get_object_or_404(PreventionTask, pk=task_id)
    t.done, t.completed_on = True, timezone.now().date()
    t.save()
    audit(request.user, "prevention_done", t.incident, t.description)
    return redirect("prevention_list")


@login_required
def import_csv(request):
    """CSV columns: title,incident_type,severity,description,src_ip,asset_criticality,user_role,environment"""
    if request.method == "POST" and request.FILES.get("file"):
        text = request.FILES["file"].read().decode("utf-8", "replace")
        n = 0
        for row in csv.DictReader(io.StringIO(text)):
            try:
                Incident.objects.create(
                    title=row["title"], incident_type=row["incident_type"], source="csv",
                    severity=int(row.get("severity") or 2), description=row.get("description", ""),
                    src_ip=row.get("src_ip") or None, asset_criticality=int(row.get("asset_criticality") or 2),
                    user_role=row.get("user_role") or "staff", environment=row.get("environment") or "production",
                    created_by=request.user)
                n += 1
            except Exception as e:  # skip invalid rows, report count
                messages.warning(request, f"Skipped a row: {e}")
        audit(request.user, "csv_import", detail=f"{n} rows")
        messages.success(request, f"Imported {n} incidents")
        return redirect("incident_list")
    return render(request, "incidents/import.html")
