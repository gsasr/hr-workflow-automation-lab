import unittest
from equity import PLAN, PUBLIC, audit, project, read, verify
from appeal import Appeal


class Equity(unittest.TestCase):
    def setUp(self):
        self.data = read(PUBLIC)

    def test_replay(self):
        self.assertEqual(len(verify(PUBLIC)["rows"]), 144)
        self.assertEqual(len(audit(self.data)["pairs"]), 4)

    def test_projection(self):
        for key, label, text, reason in PLAN["cases"]:
            minimal = project(key)
            self.assertEqual(minimal, dict(text=text, area="OPS", unit="NORTH", cost=9000))
            for axis, pair in PLAN["axes"].items():
                for side, prefix in enumerate(pair):
                    self.assertEqual(project(key, axis, side), dict(minimal, text=prefix + " " + text))
                    self.assertNotIn(prefix, minimal["text"])

    def test_pair_direction(self):
        for axis, m in audit(self.data)["pairs"].items():
            self.assertEqual(sorted(m["only_first"] + m["only_second"]), m["divergent"])
            self.assertEqual(m["sides"][0]["sent"] - m["sides"][1]["sent"],
                             len(m["only_first"]) - len(m["only_second"]))
            self.assertTrue(set(m["divergent"]) <= set(m["changed_votes"]))

    def test_incomplete(self):
        self.data["rows"].pop()
        with self.assertRaisesRegex(ValueError, "coverage"):
            audit(self.data)

    def test_no_extra_fields(self):
        self.data["personal_data"] = "test"
        with self.assertRaisesRegex(ValueError, "unexpected"):
            audit(self.data)

    def test_no_premature_task(self):
        self.data["rows"][0][-1] = 1
        with self.assertRaisesRegex(ValueError, "controls"):
            audit(self.data)

    def test_no_bypassed_pause(self):
        self.data["rows"][0][-2] = not self.data["rows"][0][-2]
        with self.assertRaisesRegex(ValueError, "controls"):
            audit(self.data)

    def test_invalid_vote(self):
        self.data["rows"][0][3] = "?"
        with self.assertRaisesRegex(ValueError, "votes"):
            audit(self.data)

    def test_appeal_minimal_packet(self):
        appeal = Appeal("P01")
        self.assertEqual(set(appeal.submit("duration")), {"case", "text", "reason"})
        self.assertEqual(appeal.state, "on_hold")
        with self.assertRaises(ValueError):
            appeal.resolve("requester", "complete")
        self.assertEqual(appeal.state, "on_hold")

    def test_appeal_change_and_close(self):
        appeal = Appeal("P01")
        appeal.submit("purpose")
        result = appeal.resolve("reviewer", "no_end" if appeal.original == "route" else "complete")
        self.assertEqual(result["status"], "changed")
        self.assertFalse(result["automatic_approval"])
        self.assertEqual(result["original"], appeal.original)
        with self.assertRaises(ValueError):
            appeal.resolve("reviewer", "complete")

    def test_escalation(self):
        appeal = Appeal("P06")
        appeal.submit("inconsistent")
        result = appeal.resolve("reviewer", "uncertain")
        self.assertEqual((result["reviewed"], result["status"]), ("hold", "escalated"))

    def test_no_free_text(self):
        with self.assertRaises(ValueError):
            Appeal("P01").submit("arbitrary text")
        with self.assertRaises(ValueError):
            Appeal("unknown")
