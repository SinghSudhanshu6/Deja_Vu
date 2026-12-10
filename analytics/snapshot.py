import hashlib, json
from incidents.models import Outcome
from .models import DatasetVersion


def make_snapshot(by="system"):
    """Snapshot only analyst-approved cases with a reproducible hash."""
    rows = [{"id": o.incident_id, "type": o.incident.incident_type, "verdict": o.verdict, "text": o.incident.text}
            for o in Outcome.objects.filter(approved_for_training=True).select_related("incident").order_by("incident_id")]
    h = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    last = DatasetVersion.objects.first()
    v = DatasetVersion.objects.create(version=(last.version + 1) if last else 1, case_count=len(rows), hash=h,
                                      created_by=by, top3_accuracy=top3_accuracy())
    return v


def top3_accuracy(holdout=0.3):
    """Leave-out evaluation: does the top-3 contain a case of the same incident type?"""
    from incidents.models import Incident
    from similarity.engine import find_matches
    closed = list(Incident.objects.filter(status="closed").order_by("id"))
    test = closed[:: max(1, int(1 / holdout))]
    if not test:
        return None
    hits = 0
    for inc in test:
        top = find_matches(inc, k=3)
        hits += any(m["incident"].incident_type == inc.incident_type for m in top)
    return round(hits / len(test), 3)
