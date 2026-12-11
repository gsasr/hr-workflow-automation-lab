import concurrent.futures
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib import error, request

from lab.ledger import Ledger, Problem
from lab.server import Destination, handler
from tools.workflows import PROCESSES, workflow

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = {"key": "test-1", "process": "service", "kind": "certificate", "subject": "SYN-0001", "unit": "NORTH"}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        location = tempfile.TemporaryDirectory()
        self.addCleanup(location.cleanup)
        self.now = 1000
        self.ledger = Ledger(Path(location.name) / "ledger.sqlite", clock=lambda: self.now)
        self.destination = Destination(Path(location.name) / "destination.sqlite")

    def outcome(self, job, outcome="ok"):
        return self.ledger.finish({"jobId": job["jobId"], "lease": job["lease"], "outcome": outcome,
                                   "receipt": "rcpt-" + job["jobId"]})

    def test_concurrent_idempotent_submit_and_claim(self):
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            results = list(pool.map(self.ledger.submit, [SAMPLE] * 12))
            jobs = list(pool.map(self.ledger.claim, ["service"] * 12))
        self.assertEqual(sum(not row["duplicate"] for row in results), 1)
        self.assertEqual(len({row["id"] for row in results}), 1)
        self.assertEqual(sum(row["claimed"] for row in jobs), 1)

    def test_lease_expiry_backoff_quarantine_and_bounded_recovery(self):
        rid = self.ledger.submit(SAMPLE)["id"]
        first = self.ledger.claim("service")
        self.now += 15
        with self.assertRaisesRegex(Problem, "stale_lease"):
            self.outcome(first)
        self.assertFalse(self.ledger.claim("service")["claimed"])
        self.now += 1
        second = self.ledger.claim("service")
        self.assertEqual(first["jobId"], second["jobId"])
        self.assertEqual(self.outcome(second, "unavailable"), {"jobState": "queued"})
        self.now += 2
        third = self.ledger.claim("service")
        self.assertEqual(self.outcome(third, "unavailable"), {"jobState": "quarantined"})
        self.assertEqual(self.ledger.history(rid)["state"], "blocked")
        self.ledger.recover(rid, {"target": "documents"})
        self.outcome(self.ledger.claim("service"), "destination-rejected")
        with self.assertRaisesRegex(Problem, "recovery_not_available"):
            self.ledger.recover(rid, {"target": "documents"})

    def test_alert_created_once_after_sla(self):
        rid = self.ledger.submit({**SAMPLE, "process": "movement", "kind": "transfer", "area": "OPS"})["id"]
        self.now += 31
        job = self.ledger.claim("movement")
        self.assertEqual(job["target"], "sla-alert")
        self.outcome(job)
        self.assertFalse(self.ledger.claim("movement")["claimed"])
        self.assertEqual(self.ledger.history(rid)["state"], "awaiting_approval")
        names = [event["event"] for event in self.ledger.history(rid)["events"]]
        self.assertEqual(names.count("sla_breached"), 1)

    def test_routing_all_documented_service_kinds(self):
        for kind, target in {"profile": "records", "policy": "knowledge", "certificate": "documents",
                             "cost-center": "finance"}.items():
            rid = self.ledger.submit({**SAMPLE, "key": kind, "kind": kind})["id"]
            self.assertEqual(self.ledger.history(rid)["jobs"][0]["target"], target)

    def test_destination_effect_concurrent_idempotency(self):
        self.ledger.submit(SAMPLE)
        job = self.ledger.claim("service")
        body = {key: job[key] for key in ("jobId", "requestId", "target")}
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            results = list(pool.map(self.destination.apply, [body] * 12))
        self.assertEqual(sum(not row["duplicate"] for row in results), 1)
        self.assertEqual(len(self.destination.history(job["requestId"])["effects"]), 1)

    def test_workflow_exports_are_reproducible_and_contain_no_secret_values(self):
        for process, title in PROCESSES.items():
            data = (ROOT / "workflows" / f"{process}.json").read_text(encoding="utf-8")
            self.assertEqual(json.loads(data), workflow(process, title))
            self.assertNotRegex(data, r"(?i)(Bearer |token=|api[_-]?key|password|Authorization)")
            self.assertEqual(data.count("127.0.0.1"), 3)

    def test_http_validation_and_role_controls(self):
        keys = {"operator": "a" * 32, "approver": "b" * 32, "worker": "c" * 32, "reviewer": "d" * 32}
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler(self.ledger, keys))
        child = threading.Thread(target=server.serve_forever, daemon=True)
        child.start()
        self.addCleanup(server.server_close)
        self.addCleanup(child.join)
        self.addCleanup(server.shutdown)

        def post(path, body, key):
            endpoint = f"http://127.0.0.1:{server.server_port}/{path}"
            req = request.Request(endpoint, data=body, headers={"Content-Type": "application/json",
                                                                "Authorization": "Bearer " + key})
            try:
                with request.urlopen(req) as res:
                    return res.status, json.load(res)
            except error.HTTPError as failure:
                with failure:
                    return failure.code, json.load(failure)

        over = b" " * 2049
        operator = keys["operator"]
        for payload, status, code in [
            (over, 413, "payload_too_large"),
            (b'{"key":', 400, "malformed_json"),
            (b'{"key":"a","key":"b"}', 400, "malformed_json"),
            (b'[]', 422, "unexpected_fields"),
            (json.dumps({**SAMPLE, "key": "<script>"}).encode(), 422, "invalid_identifier"),
            (json.dumps({**SAMPLE, "unit": "WEST"}).encode(), 422, "unknown_unit_or_area"),
            (json.dumps({**SAMPLE, "token": "sample"}).encode(), 422, "unexpected_fields"),
        ]:
            self.assertEqual(post("requests", payload, operator), (status, {"error": code}))
        self.assertEqual(post("requests", b"{}", "incorrect")[0], 401)
        self.assertEqual(post("claim/service", b"{}", operator)[0], 401)
        data = {**SAMPLE, "process": "movement", "kind": "transfer", "area": "OPS"}
        rid = post("requests", json.dumps(data).encode(), operator)[1]["id"]
        approved = b'{"decision":"approve","reason":"policy-met"}'
        self.assertEqual(post(f"requests/{rid}/approver", approved, keys["worker"])[0], 401)
        self.assertEqual(post("requests/edited/approver", approved, keys["approver"])[0], 422)
        self.assertEqual(post(f"requests/{rid}/approver", approved, keys["approver"])[0], 200)
        self.assertEqual(post(f"requests/{rid}/approver", approved, keys["approver"])[0], 409)

    def test_performance_smoke_one_hundred_synthetic_submissions(self):
        start = time.perf_counter()
        for i in range(100):
            self.ledger.submit({**SAMPLE, "key": f"perf-{i}"})
        self.assertLess(time.perf_counter() - start, 12)


if __name__ == "__main__":
    unittest.main()
