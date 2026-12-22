import json
import unittest
from collections import Counter
from review import ROOT, queues


class Assignment(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "site/governance-results.json").read_text(encoding="utf8"))

    def test_separate_technical_failures(self):
        rows = queues(self.report)
        self.assertEqual(len(dict(rows)), 54)
        self.assertEqual(Counter(q for _, q in rows), {"hrbp": 19, "requester": 13, "control": 16, "support": 6})
        self.assertEqual({k for k, q in rows if q == "support"}, {f[0] for f in self.report["faults"]})

    def test_stop_on_unverified_metrics(self):
        self.report["summary"]["expand"] = True
        with self.assertRaisesRegex(ValueError, "metrics"):
            queues(self.report)
