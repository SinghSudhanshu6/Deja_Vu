import random
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import audit
from incidents.models import Incident, Outcome, PreventionTask
from playbooks.models import Playbook

random.seed(7)
T = {
 "brute_force": ("Repeated failed SSH logins from {ip}", "{n} failed password attempts against account {u} from {ip} within 5 minutes.",
                 "Blocked source IP temporarily\nReset password\nEnabled rate limiting", "Weak lockout policy on login endpoint"),
 "credential_stuffing": ("Credential stuffing wave on student portal from {ip}", "Many distinct usernames tried once each from {ip}; leaked credential lists suspected.",
                 "Forced password reset for hit accounts\nEnabled CAPTCHA\nNotified affected users", "No MFA and no credential-breach screening"),
 "suspicious_login": ("Login from unusual device for {u}", "User {u} logged in from a new device and country at 3am. Contact {u}@uni.edu to verify.",
                 "Contacted user\nRevoked sessions\nRequired MFA re-enrollment", "MFA not enforced on staff accounts"),
 "impossible_travel": ("Impossible travel for {u}", "Account {u} logged in from India then Germany 20 minutes apart, source {ip}.",
                 "Locked account temporarily\nReset password\nReviewed mailbox rules", "Session tokens reusable across regions"),
}
IPS = ["203.0.113.5", "198.51.100.7", "192.0.2.44", "203.0.113.99", "198.51.100.23"]


class Command(BaseCommand):
    help = "Create demo users, playbooks and ~40 synthetic (clearly labeled) closed incidents"

    def handle(self, *a, **kw):
        for name, staff in (("admin", True), ("analyst1", False), ("analyst2", False)):
            u, created = User.objects.get_or_create(username=name, defaults={"is_staff": staff, "is_superuser": staff})
            if created:
                u.set_password("changeme123"); u.save()
        a1, a2 = User.objects.get(username="analyst1"), User.objects.get(username="analyst2")
        pbs = [("Enrich IP and gather logs", "brute_force", 0), ("Create ticket and notify admin", "brute_force", 1),
               ("Temporary IP block", "brute_force", 2), ("Force password reset", "credential_stuffing", 2),
               ("Tag case and start evidence collection", "credential_stuffing", 1),
               ("Lock account", "impossible_travel", 2), ("Revoke sessions and notify user", "suspicious_login", 1)]
        for n, t, tier in pbs:
            Playbook.objects.get_or_create(name=n, incident_type=t, defaults={
                "risk_tier": tier, "steps": f"{n}\nLog result in ticket"})
        if Incident.objects.exists():
            self.stdout.write("Incidents already exist, skipping."); return
        now = timezone.now()
        for i in range(40):
            typ = random.choice(list(T))
            title, desc, actions, cause = T[typ]
            ip, user = random.choice(IPS), random.choice(["jsmith", "rpatel", "mlee", "dean"])
            fp = random.random() < 0.15
            inc = Incident.objects.create(
                title=title.format(ip=ip, u=user), incident_type=typ, source="synthetic",
                severity=random.randint(1, 4), description=desc.format(ip=ip, u=user, n=random.randint(20, 300)),
                src_ip=ip, asset_criticality=random.randint(1, 3),
                user_role=random.choice(["student", "staff", "admin", "executive"]),
                environment=random.choice(["production", "production", "test"]),
                business_hours=random.random() < 0.6, created_by=a1,
                created_at=now - timedelta(days=random.randint(1, 150)))
            Outcome.objects.create(
                incident=inc, verdict="false_positive" if fp else "true_positive",
                actions_taken="No action needed" if fp else actions, time_to_resolve_min=random.randint(10, 120),
                good_outcome=not fp, root_cause=cause, closed_by=a1,
                approved_for_training=i % 2 == 0, reviewed_by=a2 if i % 2 == 0 else None)
            PreventionTask.objects.create(incident=inc, description="Enforce MFA / rate-limit login endpoint",
                                          owner="IT Security", due_date=(now + timedelta(days=14)).date())
            inc.status, inc.closed_at = "closed", inc.created_at + timedelta(hours=2)
            inc.save()
        audit("system", "seed", detail="40 synthetic incidents, 3 users (password: changeme123)")
        self.stdout.write(self.style.SUCCESS("Seeded. Login: admin / analyst1 / analyst2, password changeme123"))
