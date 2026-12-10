from django.core.management.base import BaseCommand
from analytics.snapshot import top3_accuracy
from similarity.calibration import reliability_table
from analytics.metrics import compute_metrics


class Command(BaseCommand):
    help = "E1/E2: top-3 retrieval accuracy, reliability table, metrics"

    def handle(self, *a, **kw):
        self.stdout.write(f"Top-3 retrieval accuracy: {top3_accuracy()}")
        self.stdout.write(f"Reliability bins: {reliability_table()}")
        m = compute_metrics()
        self.stdout.write(f"MTTR={m['mttr']} min, rollbacks={m['rollbacks']}, FP rate={m['false_positive_rate']}%")
