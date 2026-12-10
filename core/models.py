import hashlib, json
from django.conf import settings
from django.db import models
from django.utils import timezone


class SystemSetting(models.Model):
    """Single-row global controls (kill switch)."""
    automation_paused = models.BooleanField(default=False)

    @classmethod
    def get(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @classmethod
    def kill_switch_on(cls):
        return cls.get().automation_paused


class AuditLog(models.Model):
    """Append-only log with a hash chain for tamper evidence."""
    actor = models.CharField(max_length=150)
    event = models.CharField(max_length=100)
    obj = models.CharField(max_length=200, blank=True)
    detail = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    prev_hash = models.CharField(max_length=64, blank=True)
    hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["id"]

    def compute(self):
        payload = json.dumps([self.prev_hash, self.actor, self.event, self.obj, self.detail,
                              self.timestamp.isoformat()])
        return hashlib.sha256(payload.encode()).hexdigest()

    def save(self, *a, **kw):
        if self.pk:
            raise PermissionError("Audit log is append-only")
        last = AuditLog.objects.order_by("-id").first()
        self.prev_hash = last.hash if last else "GENESIS"
        self.hash = self.compute()
        super().save(*a, **kw)

    def delete(self, *a, **kw):
        raise PermissionError("Audit log is append-only")

    @classmethod
    def verify_chain(cls):
        prev = "GENESIS"
        for row in cls.objects.all():
            if row.prev_hash != prev or row.hash != row.compute():
                return False, row.id
            prev = row.hash
        return True, None


def audit(actor, event, obj="", detail=""):
    name = getattr(actor, "username", None) or str(actor)
    AuditLog.objects.create(actor=name, event=event, obj=str(obj), detail=detail)
