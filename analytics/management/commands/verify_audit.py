from django.core.management.base import BaseCommand
from core.models import AuditLog


class Command(BaseCommand):
    help = "Integrity check for the audit hash chain"

    def handle(self, *a, **kw):
        ok, bad = AuditLog.verify_chain()
        self.stdout.write("Audit chain OK" if ok else f"TAMPERING detected at log id {bad}")
