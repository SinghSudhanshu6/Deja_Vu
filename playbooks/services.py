from django.conf import settings
from core.models import SystemSetting, audit
from .models import ActionRun, Playbook, LEVELS


class Blocked(Exception):
    pass


def _simulate(pb):
    # Actions are recorded, not executed. Wire real connectors (firewall, IdP API) here.
    return "\n".join(f"[simulated] {s}" for s in pb.steps.splitlines() if s.strip())


def run_playbook(pb, incident, actor, reason="", automatic=False, by_match=False):
    if SystemSetting.kill_switch_on():
        raise Blocked("Kill switch is ON: automation paused.")
    if pb.risk_tier >= 3:
        raise Blocked("Tier 3 actions are never run by this system.")
    if pb.risk_tier == 2 and len(reason.strip()) < 10:
        raise Blocked("Tier 2 actions need a written reason (10+ chars).")
    if automatic and not by_match and not (pb.status == "auto" and pb.risk_tier <= 1):
        raise Blocked("Only graduated Tier 0-1 playbooks may auto-run.")
    run = ActionRun.objects.create(playbook=pb, incident=incident, executed_by=str(actor),
                                   reason=reason, automatic=automatic, result=_simulate(pb))
    pb.successful_runs += 1
    pb.save()
    audit(actor, "playbook_run", incident, f"{pb.name} auto={automatic} reason={reason}")
    evaluate_graduation(pb)
    return run


def evaluate_graduation(pb):
    n, m = settings.IM["ASSISTED_AFTER"], settings.IM["AUTO_AFTER"]
    if pb.rollback_count:
        return
    if pb.status == "manual" and pb.successful_runs >= n:
        pb.status = "assisted"
    elif (pb.status == "assisted" and pb.risk_tier <= 1 and pb.successful_runs >= m and pb.admin_signed_off):
        pb.status = "auto"
    pb.save()


def rollback(run, actor):
    run.rolled_back = True
    run.save()
    pb = run.playbook
    pb.rollback_count += 1
    pb.admin_signed_off = False
    i = LEVELS.index(pb.status)
    pb.status = LEVELS[max(0, i - 1)]      # demote one level
    pb.save()
    audit(actor, "rollback", run.incident, f"{pb.name} demoted to {pb.status} - ADMIN ALERT")


def auto_run_tier1(incident):
    if SystemSetting.kill_switch_on():
        return
    for pb in Playbook.objects.filter(incident_type=incident.incident_type, status="auto", risk_tier__lte=1):
        try:
            run_playbook(pb, incident, "system", automatic=True)
        except Blocked:
            pass


def build_guide(recs):
    """Step-by-step guide from what worked in the closest past cases."""
    steps, seen, causes = [], set(), []
    for r in recs[:3]:
        out = getattr(r.matched, "outcome", None)
        if not out or not out.good_outcome or out.verdict == "false_positive":
            continue
        for line in out.actions_taken.splitlines():
            line = line.strip()
            if line and line.lower() not in seen:
                seen.add(line.lower()); steps.append({"step": line, "from": r.matched_id})
        if out.root_cause not in causes:
            causes.append(out.root_cause)
    return {"steps": steps, "causes": causes}


def auto_handle(incident, recs):
    """>= threshold: run safe (Tier 0-1) playbooks by itself. Tier 2+ always waits for a human."""
    thr = settings.IM["AUTO_THRESHOLD"]
    if not recs or recs[0].score < thr:
        return {"mode": "guide", "ran": [], "pending": []}
    if SystemSetting.kill_switch_on():
        return {"mode": "paused", "ran": [], "pending": []}
    ran, pending = [], []
    for pb in Playbook.objects.filter(incident_type=incident.incident_type):
        if pb.risk_tier <= 1:
            try:
                run_playbook(pb, incident, "system", reason=f"auto: match {recs[0].score:.0%}", automatic=True, by_match=True)
                ran.append(pb.name)
            except Blocked:
                pass
        elif pb.risk_tier == 2:
            pending.append(pb.name)
    audit("system", "auto_handled", incident, f"match={recs[0].score:.2f} ran={ran}")
    return {"mode": "auto", "ran": ran, "pending": pending}
