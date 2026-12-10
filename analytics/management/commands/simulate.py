from django.core.management.base import BaseCommand
from incidents.models import Incident
from similarity.engine import find_matches


class Command(BaseCommand):
    help = "Simulation mode: replay closed incidents with automation DISABLED and score recommendations"

    def handle(self, *a, **kw):
        closed = list(Incident.objects.filter(status="closed").select_related("outcome"))
        good = total = 0
        for inc in closed:
            m = find_matches(inc, k=1)
            if not m:
                continue
            total += 1
            top = m[0]["incident"]
            same_verdict = top.outcome.verdict == inc.outcome.verdict
            good += same_verdict
        self.stdout.write(f"Replayed {total} cases (no actions executed). "
                          f"Top-1 verdict agreement: {good}/{total} = {good / total:.0%}" if total else "No closed cases.")
