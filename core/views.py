from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import SystemSetting, AuditLog, audit
from analytics.metrics import compute_metrics
from similarity.calibration import reliability_table


def home(request):
    """Public landing page: anyone can open it. Login is chosen from here."""
    return render(request, "home.html")


@login_required
def dashboard(request):
    return render(request, "dashboard.html", {"m": compute_metrics(), "rel": reliability_table()})


@require_POST
@user_passes_test(lambda u: u.is_staff)
def toggle_kill_switch(request):
    s = SystemSetting.get()
    s.automation_paused = not s.automation_paused
    s.save()
    audit(request.user, "kill_switch", detail=f"paused={s.automation_paused}")
    messages.warning(request, "Automation PAUSED" if s.automation_paused else "Automation resumed")
    return redirect(request.META.get("HTTP_REFERER", "dashboard"))


@login_required
def audit_view(request):
    ok, bad = AuditLog.verify_chain()
    return render(request, "audit.html", {"logs": AuditLog.objects.order_by("-id")[:200], "ok": ok, "bad": bad})
