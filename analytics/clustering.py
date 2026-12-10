from collections import Counter
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from incidents.models import Incident


def run_clustering(eps=0.9, min_samples=2):
    incs = list(Incident.objects.all())
    if len(incs) < 3:
        return {}
    X = TfidfVectorizer(stop_words="english").fit_transform([i.text + " " + i.incident_type for i in incs])
    labels = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine").fit_predict(X)
    clusters = {}
    for inc, lab in zip(incs, labels):
        inc.cluster_id = None if lab == -1 else int(lab)
        inc.save(update_fields=["cluster_id"])
        if lab != -1:
            clusters.setdefault(int(lab), []).append(inc)
    return clusters


def describe(clusters):
    out = []
    for cid, items in sorted(clusters.items()):
        ips = Counter(ip for i in items for ip in i.indicators)
        shared_ip = [ip for ip, c in ips.items() if c > 1][:3]
        techs = Counter(i.mitre_techniques for i in items).most_common(1)[0][0]
        types = Counter(i.get_incident_type_display() for i in items).most_common(1)[0][0]
        label = f"{types} ({techs})" + (f", shared IPs: {', '.join(shared_ip)}" if shared_ip else "")
        dates = sorted(i.created_at for i in items)
        out.append({"id": cid, "label": label, "size": len(items), "first": dates[0], "last": dates[-1],
                    "assets": sorted({i.get_asset_criticality_display() + "/" + i.environment for i in items}),
                    "incidents": items})
    return out
