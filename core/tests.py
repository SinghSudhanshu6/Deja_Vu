from django.contrib.auth.models import User
from django.test import TestCase
from core.models import AuditLog, audit, SystemSetting
from core.masking import mask_pii
from incidents.models import Incident
from playbooks.models import Playbook
from playbooks.services import run_playbook, rollback, Blocked


class Basics(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("a", password="x")
        self.inc = Incident.objects.create(title="t", incident_type="brute_force", description="mail bob@x.com", src_ip="1.2.3.4")

    def test_masking(self):
        self.assertNotIn("bob@x.com", self.inc.description)
        self.assertEqual(mask_pii("call +91 98765 43210"), "call [PHONE]")

    def test_audit_chain(self):
        audit(self.u, "a"); audit(self.u, "b")
        self.assertTrue(AuditLog.verify_chain()[0])
        AuditLog.objects.filter(pk=1).update(detail="tampered")
        self.assertFalse(AuditLog.verify_chain()[0])

    def test_graduation_and_demotion(self):
        pb = Playbook.objects.create(name="p", incident_type="brute_force", steps="x", risk_tier=1)
        runs = [run_playbook(pb, self.inc, self.u) for _ in range(10)]
        pb.refresh_from_db(); self.assertEqual(pb.status, "assisted")
        rollback(runs[0], self.u)
        pb.refresh_from_db(); self.assertEqual(pb.status, "manual"); self.assertEqual(pb.rollback_count, 1)

    def test_tier_rules_and_kill_switch(self):
        t2 = Playbook.objects.create(name="t2", incident_type="brute_force", steps="x", risk_tier=2)
        with self.assertRaises(Blocked): run_playbook(t2, self.inc, self.u)
        t3 = Playbook.objects.create(name="t3", incident_type="brute_force", steps="x", risk_tier=3)
        with self.assertRaises(Blocked): run_playbook(t3, self.inc, self.u, reason="long enough reason")
        s = SystemSetting.get(); s.automation_paused = True; s.save()
        t1 = Playbook.objects.create(name="t1", incident_type="brute_force", steps="x", risk_tier=1)
        with self.assertRaises(Blocked): run_playbook(t1, self.inc, self.u)
