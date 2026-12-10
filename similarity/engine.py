from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from incidents.models import Incident

W = settings.IM["WEIGHTS"]


def _struct(a, b):
    s = 0.6 * (a.incident_type == b.incident_type) + 0.2 * (a.source == b.source)
    s += 0.2 * (1 - abs(a.severity - b.severity) / 3)
    return s


def _ioc(a, b):
    x, y = set(a.indicators), set(b.indicators)
    return len(x & y) / len(x | y) if x | y else 0.0


CTX_FIELDS = [("asset_criticality", "asset criticality"), ("user_role", "user role"),
              ("environment", "environment"), ("business_hours", "business hours")]


def _ctx(a, b):
    return sum(getattr(a, f) == getattr(b, f) for f, _ in CTX_FIELDS) / len(CTX_FIELDS)


def find_matches(inc, k=5):
    """Hybrid ranking over closed cases, with explanations."""
    pool = list(Incident.objects.filter(status="closed").exclude(pk=inc.pk).select_related("outcome"))
    if not pool:
        return []
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    mat = vec.fit_transform([inc.text] + [p.text for p in pool])
    text_sims = cosine_similarity(mat[0:1], mat[1:])[0]
    results = []
    for p, ts in zip(pool, text_sims):
        parts = {"struct": _struct(inc, p), "text": float(ts), "ioc": _ioc(inc, p), "ctx": _ctx(inc, p)}
        score = sum(W[n] * v for n, v in parts.items())
        results.append((score, p, parts))
    results.sort(key=lambda r: -r[0])
    return [_explain(inc, p, score, parts) for score, p, parts in results[:k]]


def _explain(inc, p, score, parts):
    reasons = [f"{n}: {parts[n]:.2f} x weight {W[n]} = +{W[n] * parts[n]:.2f}" for n in W]
    shared = set(inc.indicators) & set(p.indicators)
    if shared:
        reasons.append("shared indicators: " + ", ".join(sorted(shared)))
    if inc.incident_type == p.incident_type:
        reasons.append(f"same incident type ({inc.get_incident_type_display()})")
    diffs, warns = [], []
    for f, label in CTX_FIELDS:
        if getattr(inc, f) != getattr(p, f):
            diffs.append(f"{label}: now {getattr(inc, f)}, then {getattr(p, f)}")
    if inc.user_role == "executive" and p.user_role != "executive":
        diffs.append("target is an executive account - consider a stricter response")
    if inc.environment == "production" and p.environment != "production":
        warns.append("past case was NOT in production")
    if p.closed_at and p.closed_at < timezone.now() - timedelta(days=settings.IM["OLD_CASE_DAYS"]):
        warns.append("past case is old - verify the steps still apply")
    out = getattr(p, "outcome", None)
    if out and (not out.good_outcome or out.verdict == "false_positive"):
        warns.append("past case had a poor outcome or was a false positive")
    return {"incident": p, "score": round(score, 4), "reasons": reasons, "differences": diffs, "warnings": warns}
