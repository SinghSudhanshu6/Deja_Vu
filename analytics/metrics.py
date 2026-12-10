from django.db.models import Avg, Count
from incidents.models import Incident, Outcome, Recommendation, PreventionTask
from playbooks.models import ActionRun
from django.utils import timezone


def compute_metrics():
    outs = Outcome.objects.all()
    rated = Recommendation.objects.filter(accepted__isnull=False)
    helpful = Recommendation.objects.filter(helpful__isnull=False)
    tasks = PreventionTask.objects.all()
    on_time = sum(1 for t in tasks if t.done and t.completed_on <= t.due_date)
    by_type = list(Incident.objects.values("incident_type").annotate(n=Count("id"), mttr=Avg("outcome__time_to_resolve_min")))
    return {
        "incidents": Incident.objects.count(),
        "open": Incident.objects.filter(status="open").count(),
        "mttr": round(outs.aggregate(a=Avg("time_to_resolve_min"))["a"] or 0, 1),
        "acceptance": round(100 * rated.filter(accepted=True).count() / rated.count()) if rated.count() else None,
        "success": round(100 * helpful.filter(helpful=True).count() / helpful.count()) if helpful.count() else None,
        "false_positive_rate": round(100 * outs.filter(verdict="false_positive").count() / outs.count()) if outs.count() else None,
        "auto_runs": ActionRun.objects.filter(automatic=True).count(),
        "rollbacks": ActionRun.objects.filter(rolled_back=True).count(),
        "prevention_total": tasks.count(),
        "prevention_on_time": on_time,
        "trained_cases": outs.filter(approved_for_training=True).count(),
        "by_type": by_type,
    }
