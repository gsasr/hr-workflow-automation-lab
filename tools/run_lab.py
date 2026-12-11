"""Provision an isolated n8n instance and record reproducible end-to-end results."""

import argparse
import contextlib
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from workflows import DISPATCH, PROCESSES, ROOT, WORKER

LEDGER = "http://127.0.0.1:8765"
DEST = "http://127.0.0.1:8766"
N8N = "http://127.0.0.1:5678"
VERSION = "2.50.9"


def call(url, payload=None, *, key=None, expected=200):
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            status, content = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, content = error.code, error.read()
    if status != expected:
        raise AssertionError(f"{req.get_method()} {url}: expected {expected}, observed {status}: {content[:280]!r}")
    if not content:
        return None
    try:
        return json.loads(content)
    except ValueError:
        return content.decode(errors="replace")


def wait_ready(url, child):
    deadline = time.monotonic() + 70
    last_error = None
    while time.monotonic() < deadline and child.poll() is None:
        try:
            call(url)
            return
        except (OSError, AssertionError) as error:
            last_error = error
            time.sleep(.2)
    raise RuntimeError(f"Service failed to become ready: {url}. Last observation: {last_error}")


def ensure_ports_free():
    for url in (f"{LEDGER}/health", f"{DEST}/health", f"{N8N}/healthz"):
        try:
            call(url)
        except urllib.error.URLError:
            continue
        raise RuntimeError(f"Service already running at {url}")


def wait_webhook_auth(process, child):
    url = f"{N8N}/webhook/hrlab-{process}"
    deadline = time.monotonic() + 45
    while child.poll() is None and time.monotonic() < deadline:
        try:
            urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST"), timeout=4).close()
        except urllib.error.HTTPError as error:
            with error:
                if error.code == 403:
                    return
                if error.code != 404:
                    raise RuntimeError(f"{process} rejected readiness check with HTTP {error.code}") from error
        except urllib.error.URLError:
            pass
        else:
            raise RuntimeError(f"{process} accepted an unauthenticated dispatch")
        time.sleep(.25)
    raise RuntimeError(f"Webhook {process} did not register")


def running(command, log, env):
    with log.open("wb") as output:
        return subprocess.Popen(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, env=env)


def halt(child):
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


class Lab:
    def __init__(self, runtime, manual=False):
        self.runtime = runtime
        self.manual = manual
        self.keys = {role: secrets.token_hex(32)
                     for role in ("worker", "operator", "approver", "reviewer", "dispatch")}
        self.results = []

    def ledger(self, path, body=None, role="operator", expected=200):
        return call(LEDGER + path, body, key=self.keys[role], expected=expected)

    def fault(self, target, mode):
        call(f"{DEST}/faults", {"target": target, "mode": mode}, key=self.keys["operator"])

    def tick(self, process):
        call(f"{N8N}/webhook/hrlab-{process}", {}, key=self.keys["dispatch"])

    def execution_rows(self, since=0):
        with contextlib.closing(sqlite3.connect(self.runtime / ".n8n/database.sqlite", timeout=5)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                'SELECT id, "workflowId", status, mode, "startedAt", "stoppedAt" '
                'FROM execution_entity WHERE id > ? ORDER BY id', (since,)
            )]

    def poll(self, process, predicate, limit=15):
        for _ in range(limit):
            self.tick(process)
            if predicate():
                return
            time.sleep(.35)
        raise AssertionError(f"Timed out waiting for {process} observation")

    def check(self, name, data, expected, exercise):
        executions = self.execution_rows()
        since = executions[-1]["id"] if executions else 0
        initial_time = time.monotonic()
        rid, observation = exercise(data)
        if rid:
            history = self.ledger(f"/requests/{rid}")
            effects = call(f"{DEST}/effects/{rid}", key=self.keys["operator"])["effects"]
            matched = {effect["id"]: effect["receipt"] for effect in effects}
            assert all(matched[job["id"]] == job["receipt"]
                       for job in history["jobs"] if job["state"] == "applied")
            assert len({effect["target"] for effect in effects}) == len(effects)
        else:
            history, effects = None, []
        time.sleep(.15)
        new_executions = self.execution_rows(since)
        assert all(row["status"] == "success" and row["mode"] == "webhook" for row in new_executions)
        self.results.append({"scenario": name, "input": data, "expected": expected,
                             "observed": observation, "wallSeconds": round(time.monotonic() - initial_time, 3),
                             "history": history, "effects": effects, "executions": new_executions})
        print(f"PASS {name} ({len(new_executions)} n8n executions)", flush=True)

    def submit(self, data):
        return self.ledger("/requests", data, expected=201)["id"]

    def history(self, rid):
        return self.ledger(f"/requests/{rid}")

    def drain(self, rid, target="notification"):
        self.poll(self.history(rid)["process"], lambda: any(
            job["target"] == target and job["state"] == "applied" for job in self.history(rid)["jobs"]
        ), limit=35)

    def complete(self, data):
        rid = self.submit(data)
        self.drain(rid)
        assert self.history(rid)["state"] == "completed"
        order = [event["target"] for event in self.history(rid)["events"] if event["event"] == "applied"]
        if data["process"] == "admission":
            assert order[:2] == ["hr", "manager"] and set(order[2:4]) == {"it", "facilities"}
            assert order[4:] == ["training", "notification"]
        return rid, {"state": "completed", "confirmedTargets": order}

    def missing(self, data):
        result = self.ledger("/requests", data, expected=422)
        assert result == {"error": "missing_fields"}
        return None, result

    def duplicate(self, data):
        rid = self.submit(data)
        repeat = self.ledger("/requests", data)
        assert repeat["id"] == rid and repeat["duplicate"]
        assert self.ledger("/requests", {**data, "subject": "SYN-0999"}, expected=409) == {
            "error": "idempotency_conflict"
        }
        self.drain(rid)
        return rid, {"sameRequest": True, "changedPayload": "409 idempotency_conflict"}

    def decision(self, rid, role, decision, reason):
        if self.manual:
            confirmation = input(f"Local {role}: enter {decision} for {rid}: ").strip()
            assert confirmation == decision
        self.ledger(f"/requests/{rid}/{role}", {"decision": decision, "reason": reason}, role=role)

    def movement(self, data, decision):
        rid = self.submit(data)
        assert self.history(rid)["state"] == "awaiting_approval"
        self.tick("movement")
        assert not self.history(rid)["jobs"]
        self.decision(rid, "approver", decision, "policy-met" if decision == "approve" else "policy-denied")
        self.drain(rid)
        state = "completed" if decision == "approve" else "rejected"
        history = self.history(rid)
        assert history["state"] == state
        assert any(job["target"] == "movement-register" for job in history["jobs"]) == (decision == "approve")
        return rid, {"state": state, "decision": decision, "manualInput": self.manual}

    def unavailable(self, data):
        self.fault("it", "unavailable")
        rid = self.submit(data)
        self.poll("admission", lambda: self.history(rid)["state"] == "blocked", limit=30)
        before = self.history(rid)
        assert {j["target"]: j["state"] for j in before["jobs"]} == {
            "hr": "applied", "manager": "applied", "it": "quarantined", "facilities": "applied"
        }
        time.sleep(max(0, before["due"] - time.time()) + .05)
        self.drain(rid, "sla-alert")
        assert sum(e["event"] == "sla_breached" for e in self.history(rid)["events"]) == 1
        self.fault("it", "clear")
        self.ledger(f"/requests/{rid}/recover", {"target": "it"})
        self.drain(rid)
        assert self.history(rid)["state"] == "completed"
        return rid, {"states": ["in_progress", "blocked", "in_progress", "completed"],
                     "partialEffectsRetained": True, "slaAlertDelivered": True}

    def timeout(self, data):
        self.fault("finance", "timeout-after-commit")
        rid = self.submit(data)
        self.drain(rid)
        self.fault("finance", "clear")
        history = self.history(rid)
        assert history["state"] == "completed"
        failures = [e["reason"] for e in history["events"] if e["event"] == "delivery_failed"]
        assert failures == ["timeout"], failures
        assert next(job for job in history["jobs"] if job["target"] == "finance")["attempts"] == 2
        return rid, {"state": "completed", "failure": "timeout", "attempts": 2, "singleFinanceEffect": True}

    def exception(self, data):
        rid = self.submit(data)
        assert self.history(rid)["state"] == "in_review"
        self.decision(rid, "reviewer", "route-records", "reviewed")
        self.drain(rid)
        assert self.history(rid)["state"] == "completed"
        return rid, {"states": ["in_review", "in_progress", "completed"], "manualInput": self.manual}

    def suite(self):
        def sample(process, kind, n, **extra):
            return {"key": f"scenario-{n}", "process": process, "kind": kind,
                    "subject": f"SYN-{n:04}", "unit": "NORTH", **extra}

        self.check("valid-admission", sample("admission", "hire", 1, area="OPS"),
                   "Five teams confirmed in dependency order; notification delivered", self.complete)
        self.check("missing-fields", sample("admission", "hire", 2),
                   "422 with missing_fields; no request or effect", self.missing)
        self.check("duplicate", sample("service", "certificate", 3),
                   "Same request ID and effect; changed payload returns 409", self.duplicate)
        self.check("approved", sample("movement", "transfer", 4, area="SALES"),
                   "Approval recorded before registration and notification", lambda d: self.movement(d, "approve"))
        self.check("rejected", sample("movement", "transfer", 5, area="OPS"),
                   "Rejection and notification, with no movement registration", lambda d: self.movement(d, "reject"))
        self.check("destination-unavailable", sample("admission", "hire", 6, area="OPS"),
                   "Three failing IT attempts, quarantine, SLA alert, audited recovery and completion", self.unavailable)
        self.check("timeout-recovery", sample("service", "cost-center", 7),
                   "Remote commit, timeout, retry with the same ID, one finance effect", self.timeout)
        self.check("exception-review", sample("service", "other", 8),
                   "Review queue, authorized routing and completion", self.exception)


def metrics(results):
    histories = [row["history"] for row in results if row["history"]]
    events = [event for history in histories for event in history["events"]]
    terminal = [history for history in histories if history["ended"] is not None]
    approval = [event["at"] - history["created"] for history in histories
                for event in history["events"] if event["event"] == "decision" and event["role"] == "approver"]
    average = lambda values: round(sum(values) / len(values), 3) if values else None
    count = lambda name: sum(event["event"] == name for event in events)
    return {
        "accepted": len(histories), "completed": sum(h["state"] == "completed" for h in histories),
        "rejected": sum(h["state"] == "rejected" for h in histories),
        "meanBusinessSeconds": average([h["ended"] - h["created"] for h in terminal]),
        "meanApprovalSeconds": average(approval),
        "manualRoleActions": count("decision") + count("manual_recovery"),
        "deliveryFailures": count("delivery_failed"), "dispatches": count("dispatch"),
        "retriesScheduled": count("retry_scheduled"), "duplicatesBlocked": count("duplicate_blocked"),
        "withinSla": sum(h["ended"] <= h["due"] for h in terminal), "terminal": len(terminal),
        "exceptionsRouted": count("review_routed"), "quarantinedJobs": count("quarantined"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manual", action="store_true", help="Require live keyboard confirmation for review")
    parser.add_argument("--output", type=Path, default=ROOT / "site/evidence.json")
    args = parser.parse_args()
    ensure_ports_free()
    runtime = ROOT / ".runtime"
    runtime.mkdir(exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix="run-", dir=runtime))
    lab = Lab(session, args.manual)
    env = {**os.environ, **{f"HRLAB_{role.upper()}": key for role, key in lab.keys.items()},
           "N8N_USER_FOLDER": str(session), "N8N_LISTEN_ADDRESS": "127.0.0.1",
           "N8N_HOST": "127.0.0.1", "N8N_PROTOCOL": "http", "N8N_SECURE_COOKIE": "false",
           "N8N_ENCRYPTION_KEY": secrets.token_hex(32), "N8N_DIAGNOSTICS_ENABLED": "false",
           "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_PERSONALIZATION_ENABLED": "false",
           "N8N_TEMPLATES_ENABLED": "false", "N8N_RUNNERS_MODE": "external",
           "N8N_RUNNERS_AUTH_TOKEN": secrets.token_hex(32), "N8N_UNVERIFIED_PACKAGES_ENABLED": "false",
           "N8N_USE_WORKFLOW_PUBLICATION_SERVICE": "false",
           "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "false",
           "NODES_EXCLUDE": '["n8n-nodes-base.executeCommand","n8n-nodes-base.localFileTrigger"]'}
    binary = ROOT / ".runtime/n8n/node_modules/n8n/bin/n8n"
    cli = ["node", str(binary)]
    print(f"Runtime logs: {session.relative_to(ROOT)}", flush=True)
    version = subprocess.check_output([*cli, "--version"], cwd=ROOT, env=env, text=True).strip()
    assert version == VERSION, version
    def provision(*args):
        with (session / "provision.log").open("ab") as log:
            subprocess.run([*cli, *args], env=env, stdout=log, stderr=subprocess.STDOUT, check=True)

    creds = session / "credentials.json"
    creds.write_text(json.dumps([
        {**credential, "type": "httpHeaderAuth",
         "data": {"name": "Authorization", "value": f"Bearer {lab.keys[role]}"}}
        for credential, role in ((WORKER, "worker"), (DISPATCH, "dispatch"))
    ]), encoding="utf-8")
    try:
        provision("import:credentials", f"--input={creds}")
    finally:
        creds.unlink(missing_ok=True)
    provision("import:workflow", "--separate", f"--input={ROOT / 'workflows'}")
    for process in PROCESSES:
        provision("publish:workflow", f"--id=hrlab{process.title()}01")
    with contextlib.ExitStack() as stack:
        for service, endpoint in (("ledger", LEDGER), ("destination", DEST)):
            child = running([sys.executable, "-m", "lab.server", service, "--runtime", str(session)],
                            session / f"{service}.log", env)
            stack.callback(halt, child)
            wait_ready(endpoint + "/health", child)
        n8n = running([*cli, "start"], session / "n8n.log", env)
        stack.callback(halt, n8n)
        wait_ready(f"{N8N}/healthz/readiness", n8n)
        for process in PROCESSES:
            wait_webhook_auth(process, n8n)
        lab.suite()
        assert all(row["executions"] for row in lab.results if row["history"])
    report = {"source": "n8n local webhook executions and two SQLite-backed REST services",
              "n8n": version, "node": subprocess.check_output(["node", "--version"], text=True).strip(),
              "recordedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "metrics": metrics(lab.results), "scenarios": lab.results}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
