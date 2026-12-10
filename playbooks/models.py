from django.conf import settings
from django.db import models
from incidents.models import Incident, TYPES

LEVELS = ["manual", "assisted", "auto"]


class Playbook(models.Model):
    name = models.CharField(max_length=100)
    incident_type = models.CharField(max_length=30, choices=TYPES)
    steps = models.TextField(help_text="One step per line")
    risk_tier = models.IntegerField(choices=[(0, "0 read-only"), (1, "1 low-risk reversible"),
                                             (2, "2 reversible, business impact"), (3, "3 high impact")])
    status = models.CharField(max_length=10, default="manual",
                              choices=[("manual", "Manual only"), ("assisted", "One-click approve"), ("auto", "Auto (Tier 1)")])
    successful_runs = models.IntegerField(default=0)
    rollback_count = models.IntegerField(default=0)
    admin_signed_off = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class ActionRun(models.Model):
    playbook = models.ForeignKey(Playbook, on_delete=models.CASCADE, related_name="runs")
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="runs")
    executed_by = models.CharField(max_length=150)
    reason = models.CharField(max_length=300, blank=True)
    automatic = models.BooleanField(default=False)
    result = models.TextField(blank=True)
    rolled_back = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
