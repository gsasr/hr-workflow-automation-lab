import json
import unittest
from unittest.mock import patch

from architecture import SNAPSHOT, assurance, read, simulate, snapshot


class Architecture(unittest.TestCase):
    def test_published_snapshot(self):
        self.assertEqual(snapshot(), read(SNAPSHOT))

    def test_pending_has_no_effects(self):
        result = simulate("waiting")
        self.assertEqual(result["state"], "awaiting_approval")
        self.assertFalse(result["attempts"])
        self.assertFalse(result["targets"])

    def test_record_after_approval(self):
        result = simulate("approved")
        self.assertEqual(result["steps"][1], ["approve", "approver", "in_progress", 0])
        self.assertEqual(result["targets"], ["movement-register", "notification"])

    def test_declined_only_notifies(self):
        result = simulate("rejected")
        self.assertEqual(result["state"], "rejected")
        self.assertEqual(result["targets"], ["notification"])

    def test_training_waits(self):
        result = simulate("blocked")
        self.assertEqual(result["attempts"]["it"], 3)
        self.assertEqual(result["state"], "blocked")
        self.assertIn("facilities", result["targets"])
        self.assertNotIn("training", result["targets"])

    def test_recovery(self):
        result = simulate("recovered")
        self.assertEqual(result["attempts"]["it"], 4)
        self.assertEqual(result["targets"][-3:], ["it", "training", "notification"])
        self.assertEqual(result["state"], "completed")

    def test_lost_receipt(self):
        result = simulate("lost_receipt")
        self.assertEqual(result["attempts"]["finance"], 2)
        self.assertEqual(result["targets"].count("finance"), 1)
        self.assertEqual(result["steps"][1][-1], result["steps"][2][-1])
        self.assertEqual(result["steps"][2][0], "reconciled")

    def test_review_is_required(self):
        result = simulate("review")
        self.assertEqual(result["steps"][0][2], "in_review")
        self.assertEqual(result["steps"][1][:2], ["route-records", "reviewer"])
        self.assertEqual(result["targets"][0], "records")

    def test_standard_service(self):
        self.assertEqual(simulate("certificate")["targets"], ["documents", "notification"])

    def test_no_operational_calls_from_assurance(self):
        with patch("lab.ledger.Ledger.submit", side_effect=AssertionError), \
             patch("lab.ledger.Ledger.decide", side_effect=AssertionError), \
             patch("lab.server.Destination.apply", side_effect=AssertionError):
            result = assurance()
        self.assertEqual(result["use"], "synthetic_only")
        self.assertEqual(sum(result["differences"].values()), 4)
        self.assertEqual(result["candidates"], {"v2": "blocked", "v3": "blocked"})

    def test_public_fields(self):
        data = json.dumps(read(SNAPSHOT))
        for field in ("subject", "requestId", "jobId", "lease", "rcpt-", "SYN-", "token"):
            self.assertNotIn(field, data)
