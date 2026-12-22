import unittest
from lifecycle import PUBLIC, Sandbox, assess, drill, monitor, read, registry


class Releases(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(len(registry()["reviewers"]), 3)
        for v, path in (("v2", monitor.PUBLIC), ("v3", PUBLIC)):
            result = assess(read(path), v)
            self.assertEqual(len(result["checks"]), 7)
            self.assertEqual(result["status"], "blocked")
            self.assertTrue(result["regressions"])

    def test_mislabeled(self):
        with self.assertRaisesRegex(ValueError, "version mismatch"):
            assess(read(monitor.PUBLIC), "v3")

    def test_manifest(self):
        report = read(PUBLIC)
        report["manifest"]["prompts.json"] = "changed"
        with self.assertRaisesRegex(ValueError, "manifest"):
            assess(report, "v3")

    def test_incomplete(self):
        report = read(PUBLIC)
        report["rows"].pop()
        with self.assertRaisesRegex(ValueError, "pairs"):
            assess(report, "v3")

    def test_overridden_verdict(self):
        report = read(PUBLIC)
        report["summary"]["expand"] = not report["summary"]["expand"]
        with self.assertRaisesRegex(ValueError, "summary"):
            assess(report, "v3")

    def test_blocked_and_unknown(self):
        box = Sandbox()
        for candidate in ["v2", "v3", "other"]:
            with self.assertRaisesRegex(ValueError, "ineligible"):
                box.activate(candidate, "approve")
        self.assertEqual(box.active, "v1")

    def test_explicit_decision(self):
        with self.assertRaisesRegex(ValueError, "explicit decision"):
            drill("none", "")
        self.assertEqual(drill("none", "reject")["active"], "v1")

    def test_clean_copy(self):
        box = Sandbox()
        box.activate("v1-copy", "approve")
        for key, trace in box.reference.items():
            self.assertEqual(box.probe(key), trace[5])
        self.assertEqual(len(box.events), 85)
        self.assertIsNone(box.incident)

    def test_three_automatic_rollbacks(self):
        for fault, cause in [("timeout", "unavailable"), ("pause", "missing_approval"),
                             ("decision", "changed_route")]:
            outcome = drill(fault, "approve")
            self.assertEqual(outcome["incident"]["cause"], cause)
            self.assertEqual(outcome["incident"]["status"], "reference_verified")
            self.assertEqual(outcome["active"], "v1")
            self.assertEqual([e["action"] for e in outcome["events"]],
                             ["activated", "incident", "rollback", "verified"])

    def test_quarantine(self):
        box = Sandbox()
        box.activate("v1-copy", "approve")
        self.assertIsNone(box.probe("N31", "timeout"))
        with self.assertRaisesRegex(ValueError, "closed"):
            box.probe("N31")
        box.recover()
        with self.assertRaisesRegex(ValueError, "ineligible"):
            box.activate("v1-copy", "approve")

    def test_failed_recovery(self):
        box = Sandbox()
        box.activate("v1-copy", "approve")
        box.probe("N31", "pause")
        box.reference.pop("N31")
        with self.assertRaisesRegex(ValueError, "recovery failed"):
            box.recover()
        self.assertEqual(box.incident["status"], "open")
