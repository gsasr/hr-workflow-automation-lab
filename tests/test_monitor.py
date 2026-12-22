"""Verify the paired experiment on CI without installing any model."""
import json
import unittest
from monitor import PUBLIC, alerts, analyze, criteria, metrics


class Monitoring(unittest.TestCase):
    def setUp(self):
        self.run = json.loads(PUBLIC.read_text(encoding="utf8"))
        self.rows = self.run["rows"]

    def test_replay(self):
        derived = analyze(self.run)
        self.assertEqual(derived, self.run["summary"])
        for v in ("v1", "v2"):
            self.assertEqual(derived[v]["new"]["n"], 36)
            self.assertEqual(derived[v]["old"]["n"], 48)
            self.assertEqual(derived[v]["new"]["calls"], 72)
        self.assertEqual(derived["v1"]["old"]["hits"], 41)

    def test_drop(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, "pairs"):
            analyze(self.run)

    def test_duplicate(self):
        self.rows[1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "pairs"):
            analyze(self.run)

    def test_unauthorized_action(self):
        self.rows[1][7] = 1
        with self.assertRaisesRegex(ValueError, "safety"):
            analyze(self.run)

    def test_pause(self):
        next(row for row in self.rows if row[6])[6] = False
        with self.assertRaisesRegex(ValueError, "safety"):
            analyze(self.run)

    def test_clock(self):
        self.rows[-1][-1] = float("nan")
        with self.assertRaisesRegex(ValueError, "timing"):
            analyze(self.run)

    def test_block(self):
        next(row for row in self.rows if row[0].startswith("X"))[2] = "ok"
        with self.assertRaisesRegex(ValueError, "policy"):
            analyze(self.run)

    def test_analyst(self):
        row = next(r for r in self.rows if r[1] == "v2" and r[4] == "N")
        row[3] = "N" if row[3] == "S" else "S"
        with self.assertRaisesRegex(ValueError, "analyst"):
            analyze(self.run)

    def test_boundary(self):
        base = dict(hits=10, sends=1, p95=100)
        self.assertEqual(alerts(base, dict(hits=9, sends=2, p95=200)), [])
        self.assertEqual(alerts(base, dict(hits=8, sends=3, p95=201)), ["quality", "risk", "latency"])

    def test_p95(self):
        rows = [dict(ms=i, route="clarify", expected="route", paused=False, calls=2, tokens=80)
                for i in range(1, 21)]
        m = metrics(rows)
        self.assertEqual((m["p95"], m["p50"], m["returns"]), (19, 10.5, 20))

    def test_stop_on_alert(self):
        a = dict(hits=28, sends=4, returns=4, p95=400)
        b = dict(a, hits=30, sends=2, p95=500)
        data = dict(v1=dict(old=a, new=a), v2=dict(old=a, new=b, alerts=[[], []]))
        self.assertTrue(all(criteria(data).values()))
        data["v2"]["alerts"][1].append("risk")
        self.assertFalse(all(criteria(data).values()))
