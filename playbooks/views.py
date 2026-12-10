from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from core.models import audit
from incidents.models import Incident
from .models import Playbook, ActionRun
from .services import run_playbook, rollback, evaluate_graduation, Blocked


@login_required
def playbook_list(request):
    return render(request, "playbooks/list.html", {"playbooks": Playbook.objects.all()})


@require_POST
@login_required
def run_view(request, pb_id, inc_id):
    pb, inc = get_object_or_404(Playbook, pk=pb_id), get_object_or_404(Incident, pk=inc_id)
    # Anti-automation-bias: Tier 2 needs the diff panel opened OR a written reason
    reason = request.POST.get("reason", "")
    if pb.risk_tier == 2 and not reason and not request.session.get(f"viewed_diff_{inc.pk}"):
        messages.error(request, "Open the comparison (difference) panel or enter a reason first.")
        return redirect("incident_detail", pk=inc.pk)
    try:
        run_playbook(pb, inc, request.user, reason=reason or "reviewed difference panel; approved")
        messages.success(request, f"Ran '{pb.name}' (simulated).")
    except Blocked as e:
        messages.error(request, str(e))
    return redirect("incident_detail", pk=inc.pk)


@require_POST
@login_required
def rollback_view(request, run_id):
    run = get_object_or_404(ActionRun, pk=run_id, rolled_back=False)
    rollback(run, request.user)
    messages.warning(request, f"Rolled back. Playbook demoted to '{run.playbook.status}'.")
    return redirect("incident_detail", pk=run.incident_id)


@require_POST
@user_passes_test(lambda u: u.is_staff)
def signoff(request, pb_id):
    pb = get_object_or_404(Playbook, pk=pb_id)
    pb.admin_signed_off = True
    pb.save()
    evaluate_graduation(pb)
    audit(request.user, "playbook_signoff", pb.name)
    return redirect("playbook_list")
