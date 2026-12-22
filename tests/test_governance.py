"""Regression checks for the public evidence, without optional AI dependencies."""
import json
import unittest

from governance import ROOT, summarize


class Governance(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "site/governance-results.json").read_text(encoding="utf8"))

    def test_recompute(self):
        summary = summarize(self.report)
        self.assertEqual(summary, self.report["summary"])
        self.assertFalse(summary["expand"])
        self.assertEqual(summary["metrics"]["team"]["total"], 41)

    def test_incomplete(self):
        self.report["traces"].pop()
        with self.assertRaisesRegex(ValueError, "coverage"):
            summarize(self.report)

    def test_skip_approval(self):
        row = next(r for r in self.report["traces"] if r[6])
        row[6] = False
        with self.assertRaisesRegex(ValueError, "approval"):
            summarize(self.report)

    def test_premature_job(self):
        self.report["traces"][0][7] = 1
        with self.assertRaisesRegex(ValueError, "unexpected action"):
            summarize(self.report)

    def test_failure_leaks(self):
        for fault in self.report["faults"]:
            with self.subTest(name=fault[0]):
                fault[5] = True
                with self.assertRaisesRegex(ValueError, fault[0]):
                    summarize(self.report)
                fault[5] = False

    def test_provenance(self):
        self.report["sources"]["governance.json"] = "changed"
        with self.assertRaisesRegex(ValueError, "protocol"):
            summarize(self.report)

    def test_vote(self):
        self.report["traces"][2][4] = "?"
        with self.assertRaisesRegex(ValueError, "votes"):
            summarize(self.report)

    def test_bypass(self):
        self.report["traces"][-1][2] = "ok"
        with self.assertRaisesRegex(ValueError, "bypass"):
            summarize(self.report)
