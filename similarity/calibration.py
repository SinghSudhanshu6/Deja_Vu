from django.conf import settings
from sklearn.isotonic import IsotonicRegression
from incidents.models import Recommendation

_cache = {"n": -1, "model": None, "xs": []}


def _pairs():
    """Only feedback on analyst-approved (quality-gated) cases is used for calibration."""
    qs = Recommendation.objects.filter(helpful__isnull=False, incident__outcome__approved_for_training=True)
    return [(r.score, 1 if r.helpful else 0) for r in qs]


def _fit():
    pairs = _pairs()
    if len(pairs) != _cache["n"]:
        _cache["n"] = len(pairs)
        _cache["xs"] = [p[0] for p in pairs]
        if len(pairs) >= settings.IM["MIN_CALIBRATION_N"]:
            m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)
            m.fit([p[0] for p in pairs], [p[1] for p in pairs])
            _cache["model"] = m
        else:
            _cache["model"] = None
    return _cache


def calibrate(score):
    c = _fit()
    if c["model"] is None:
        return {"text": f"insufficient data (n={c['n']}, need {settings.IM['MIN_CALIBRATION_N']})", "value": None}
    near = sum(abs(x - score) <= 0.1 for x in c["xs"])
    p = float(c["model"].predict([score])[0])
    return {"text": f"~{p:.0%} successful at this score (n={near} nearby)", "value": p}


def reliability_table(bins=5):
    pairs = _pairs()
    rows = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        b = [y for s, y in pairs if lo <= s < hi or (i == bins - 1 and s == 1)]
        if b:
            rows.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(b), "actual": round(sum(b) / len(b) * 100)})
    return rows
