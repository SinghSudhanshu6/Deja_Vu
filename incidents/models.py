from django.conf import settings
from django.db import models
from django.utils import timezone
from core.masking import mask_pii

TYPES = [("brute_force", "Brute force"), ("credential_stuffing", "Credential stuffing"),
         ("suspicious_login", "Suspicious login"), ("impossible_travel", "Impossible travel")]
SEVERITY = [(1, "Low"), (2, "Medium"), (3, "High"), (4, "Critical")]
CRIT = [(1, "Low"), (2, "Medium"), (3, "High")]
ROLES = [("student", "Student"), ("staff", "Staff"), ("admin", "Admin"), ("executive", "Executive")]
ENVS = [("test", "Test"), ("production", "Production")]
MITRE = {"brute_force": "T1110.001", "credential_stuffing": "T1110.004",
         "suspicious_login": "T1078", "impossible_travel": "T1078"}


class Incident(models.Model):
    title = models.CharField(max_length=200)
    incident_type = models.CharField(max_length=30, choices=TYPES)
    source = models.CharField(max_length=50, default="manual")
    severity = models.IntegerField(choices=SEVERITY, default=2)
    status = models.CharField(max_length=10, default="open", choices=[("open", "Open"), ("closed", "Closed")])
    description = models.TextField(help_text="Emails/phone numbers are masked automatically")
    src_ip = models.GenericIPAddressField(null=True, blank=True)
    indicators = models.JSONField(default=list, blank=True)
    asset_criticality = models.IntegerField(choices=CRIT, default=2)
    user_role = models.CharField(max_length=20, choices=ROLES, default="staff")
    environment = models.CharField(max_length=12, choices=ENVS, default="production")
    business_hours = models.BooleanField(default=True)
    mitre_techniques = models.CharField(max_length=100, blank=True)
    cluster_id = models.IntegerField(null=True, blank=True)
    pii_masked = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def save(self, *a, **kw):
        self.description = mask_pii(self.description)
        self.title = mask_pii(self.title)
        if self.src_ip and self.src_ip not in self.indicators:
            self.indicators = list(self.indicators) + [self.src_ip]
        if not self.mitre_techniques:
            self.mitre_techniques = MITRE.get(self.incident_type, "")
        super().save(*a, **kw)

    def __str__(self):
        return f"#{self.pk} {self.title}"

    @property
    def text(self):
        return f"{self.title} {self.description} {self.get_incident_type_display()}"


class Outcome(models.Model):
    VERDICTS = [("true_positive", "True positive"), ("false_positive", "False positive"),
                ("benign", "Benign / expected")]
    incident = models.OneToOneField(Incident, on_delete=models.CASCADE, related_name="outcome")
    verdict = models.CharField(max_length=20, choices=VERDICTS)
    actions_taken = models.TextField(help_text="What was done (one action per line)")
    time_to_resolve_min = models.PositiveIntegerField(default=0)
    good_outcome = models.BooleanField(default=True)
    analyst_notes = models.TextField(blank=True)
    root_cause = models.TextField()
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    # Quality gate: second person must approve before it can train models
    approved_for_training = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")


class PreventionTask(models.Model):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="prevention")
    description = models.CharField(max_length=300)
    owner = models.CharField(max_length=100)
    due_date = models.DateField()
    done = models.BooleanField(default=False)
    completed_on = models.DateField(null=True, blank=True)

    @property
    def overdue(self):
        return not self.done and self.due_date < timezone.now().date()


class Recommendation(models.Model):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="recommendations")
    matched = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="+")
    score = models.FloatField()
    reasons = models.JSONField(default=list)
    differences = models.JSONField(default=list)
    warnings = models.JSONField(default=list)
    accepted = models.BooleanField(null=True)
    helpful = models.BooleanField(null=True, help_text="Analyst feedback: did it lead to a good result")
    rated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
