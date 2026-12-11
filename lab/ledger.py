"""Transactional request, queue and audit state for the synthetic HR operation."""

import hashlib
import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager

PROCESSES = {
    "movement": {"kinds": {"transfer"}, "fields": {"unit", "area"}, "sla": 30},
    "admission": {"kinds": {"hire"}, "fields": {"unit", "area"}, "sla": 20},
    "service": {
        "kinds": {"profile", "certificate", "cost-center", "policy", "other"},
        "fields": {"unit"}, "sla": 25,
    },
}
POLICY = {"NORTH": {"OPS", "SALES"}, "SOUTH": {"OPS", "TECH"}}
ADMISSION = {"hr": (), "manager": ("hr",), "it": ("manager",),
             "facilities": ("manager",), "training": ("it", "facilities")}
SERVICES = {"profile": "records", "certificate": "documents",
            "cost-center": "finance", "policy": "knowledge"}
MAX_ATTEMPTS = 3
LEASE_SECONDS = 15
TERMINAL = {"completed", "rejected"}
PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
UUID_PATTERN = re.compile(r"[0-9a-f]{32}\Z")


class Problem(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


def token(value):
    if not isinstance(value, str) or not PATTERN.fullmatch(value):
        raise Problem(422, "invalid_identifier")
    return value


def shape(data, required, optional=()):
    if not isinstance(data, dict) or set(data) - set(required) - set(optional):
        raise Problem(422, "unexpected_fields")
    if set(required) - set(data):
        raise Problem(422, "missing_fields")


class Ledger:
    def __init__(self, path, clock=time.time):
        self.path = path
        self.clock = clock
        with self.transaction() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS requests (
                    id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, digest TEXT NOT NULL,
                    process TEXT NOT NULL, kind TEXT NOT NULL, state TEXT NOT NULL,
                    created REAL NOT NULL, due REAL NOT NULL, ended REAL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, request_id TEXT REFERENCES requests(id),
                    target TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                    round INTEGER NOT NULL DEFAULT 0, available REAL NOT NULL,
                    lease TEXT, expires REAL, receipt TEXT, UNIQUE(request_id,target)
                );
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY, request_id TEXT REFERENCES requests(id),
                    at REAL NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS job_queue ON jobs(state,available);
            """)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def event(self, db, rid, event, **detail):
        db.execute("INSERT INTO events(request_id,at,event,detail) VALUES(?,?,?,?)",
                   (rid, self.clock(), event, json.dumps(detail, sort_keys=True)))

    def move(self, db, request, state):
        rid = request["id"]
        db.execute("UPDATE requests SET state=?, ended=? WHERE id=?",
                   (state, self.clock() if state in TERMINAL else None, rid))
        self.event(db, rid, "state", previous=request["state"], current=state)

    def request(self, db, rid):
        if not isinstance(rid, str) or not UUID_PATTERN.fullmatch(rid):
            raise Problem(422, "invalid_request_id")
        request = db.execute("SELECT * FROM requests WHERE id=?", (rid,)).fetchone()
        if not request:
            raise Problem(404, "unknown_request")
        return request

    def enqueue(self, db, rid, target):
        job_id = uuid.uuid4().hex
        db.execute("INSERT INTO jobs(id,request_id,target,state,available) VALUES(?,?,?,?,?)",
                   (job_id, rid, target, "queued", self.clock()))
        self.event(db, rid, "queued", target=target)

    def submit(self, data):
        shape(data, {"key", "process", "kind", "subject", "unit"}, {"area"})
        for value in data.values():
            token(value)
        process, kind = data["process"], data["kind"]
        config = PROCESSES.get(process)
        if not config or kind not in config["kinds"]:
            raise Problem(422, "invalid_process_or_kind")
        if config["fields"] - set(data):
            raise Problem(422, "missing_fields")
        if not re.fullmatch(r"SYN-[0-9]{4}", data["subject"]):
            raise Problem(422, "synthetic_subject_required")
        if data["unit"] not in POLICY or ("area" in data and data["area"] not in POLICY[data["unit"]]):
            raise Problem(422, "unknown_unit_or_area")
        digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
        with self.transaction() as db:
            existing = db.execute("SELECT * FROM requests WHERE request_key=?", (data["key"],)).fetchone()
            if existing:
                if existing["digest"] != digest:
                    raise Problem(409, "idempotency_conflict")
                self.event(db, existing["id"], "duplicate_blocked")
                return {"id": existing["id"], "state": existing["state"], "duplicate": True}
            rid, now = uuid.uuid4().hex, self.clock()
            state = {"movement": "awaiting_approval", "admission": "in_progress",
                     "service": "in_review" if kind == "other" else "in_progress"}[process]
            db.execute("INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,NULL)",
                       (rid, data["key"], digest, process, kind, state, now, now + config["sla"]))
            self.event(db, rid, "state", previous=None, current=state)
            self.event(db, rid, "validated", unit=data["unit"], area=data.get("area"),
                       policy="synthetic-v1")
            if process == "movement":
                self.event(db, rid, "approval_routed", queue=f"hrbp-{data['unit'].lower()}")
            elif process == "admission":
                self.enqueue(db, rid, "hr")
            elif kind == "other":
                self.event(db, rid, "review_routed", queue="service-review")
            else:
                self.enqueue(db, rid, SERVICES[kind])
            return {"id": rid, "state": state, "duplicate": False}

    def decide(self, rid, data, role):
        shape(data, {"decision", "reason"})
        decision = token(data["decision"])
        reason = token(data["reason"])
        if reason not in {"policy-met", "policy-denied", "reviewed", "out-of-scope"}:
            raise Problem(422, "invalid_reason")
        with self.transaction() as db:
            request = self.request(db, rid)
            if role == "approver" and request["state"] == "awaiting_approval":
                decisions = {"approve": ("movement-register", "policy-met"), "reject": (None, "policy-denied")}
            elif role == "reviewer" and request["state"] == "in_review":
                decisions = {"route-records": ("records", "reviewed"), "reject": (None, "out-of-scope")}
            else:
                raise Problem(409, "decision_not_available")
            if decision not in decisions:
                raise Problem(422, "invalid_decision")
            target, required_reason = decisions[decision]
            if reason != required_reason:
                raise Problem(422, "reason_does_not_match_decision")
            self.event(db, rid, "decision", role=role, decision=decision, reason=reason)
            self.move(db, request, "in_progress" if target else "rejected")
            self.enqueue(db, rid, target or "notification")
            return {"id": rid, "state": "in_progress" if target else "rejected"}

    def claim(self, process):
        if process not in PROCESSES:
            raise Problem(404, "unknown_process")
        with self.transaction() as db:
            now = self.clock()
            overdue = db.execute("""
                SELECT id FROM requests r WHERE process=? AND due<=?
                AND (ended IS NULL OR ended>due)
                AND NOT EXISTS (SELECT 1 FROM jobs WHERE request_id=r.id AND target='sla-alert')
            """, (process, now)).fetchall()
            for request in overdue:
                self.event(db, request["id"], "sla_breached")
                self.enqueue(db, request["id"], "sla-alert")
            expired = db.execute("""
                SELECT j.* FROM jobs j JOIN requests r ON r.id=j.request_id
                WHERE r.process=? AND j.state='leased' AND j.expires<=?
            """, (process, now)).fetchall()
            for job in expired:
                self.fail(db, job, "lease-expired")
            job = db.execute("""
                SELECT j.* FROM jobs j JOIN requests r ON r.id=j.request_id
                WHERE r.process=? AND j.available<=? AND j.state='queued'
                ORDER BY j.available,j.rowid LIMIT 1
            """, (process, now)).fetchone()
            if not job:
                return {"claimed": False}
            lease = uuid.uuid4().hex
            db.execute("""
                UPDATE jobs SET state='leased', attempts=attempts+1, lease=?, expires=? WHERE id=?
            """, (lease, now + LEASE_SECONDS, job["id"]))
            self.event(db, job["request_id"], "dispatch", target=job["target"],
                       attempt=job["attempts"] + 1, round=job["round"])
            return {"claimed": True, "jobId": job["id"], "requestId": job["request_id"],
                    "target": job["target"], "lease": lease}

    def fail(self, db, job, reason):
        rid = job["request_id"]
        self.event(db, rid, "delivery_failed", target=job["target"], reason=reason)
        if job["attempts"] < MAX_ATTEMPTS and reason != "destination-rejected":
            delay = 2 ** (job["attempts"] - 1)
            db.execute("UPDATE jobs SET state='queued',available=?,lease=NULL,expires=NULL WHERE id=?",
                       (self.clock() + delay, job["id"]))
            self.event(db, rid, "retry_scheduled", target=job["target"], delay_s=delay)
            return "queued"
        db.execute("UPDATE jobs SET state='quarantined',lease=NULL,expires=NULL WHERE id=?", (job["id"],))
        self.event(db, rid, "quarantined", target=job["target"])
        request = self.request(db, rid)
        if self.business_job(job) and request["state"] == "in_progress":
            self.move(db, request, "blocked")
        return "quarantined"

    @staticmethod
    def business_job(job):
        return job["target"] not in {"notification", "sla-alert"}

    def finish(self, data):
        shape(data, {"jobId", "lease", "outcome"}, {"receipt"})
        for field in ("jobId", "lease"):
            if not isinstance(data[field], str) or not UUID_PATTERN.fullmatch(data[field]):
                raise Problem(422, "invalid_identifier")
        outcome = token(data["outcome"])
        if outcome not in {"ok", "timeout", "unavailable", "destination-rejected"}:
            raise Problem(422, "invalid_outcome")
        if outcome == "ok" and (not isinstance(data.get("receipt"), str)
                                or data["receipt"] != "rcpt-" + data["jobId"]):
            raise Problem(422, "invalid_receipt")
        with self.transaction() as db:
            job = db.execute("SELECT * FROM jobs WHERE id=?", (data["jobId"],)).fetchone()
            if not job or job["state"] != "leased" or job["lease"] != data["lease"] or job["expires"] <= self.clock():
                raise Problem(409, "stale_lease")
            if outcome != "ok":
                return {"jobState": self.fail(db, job, outcome)}
            rid = job["request_id"]
            db.execute("UPDATE jobs SET state='applied',receipt=?,lease=NULL,expires=NULL WHERE id=?",
                       (data["receipt"], job["id"]))
            self.event(db, rid, "applied", target=job["target"], receipt=data["receipt"])
            if self.business_job(job):
                self.advance(db, rid)
            return {"jobState": "applied"}

    def advance(self, db, rid):
        request = self.request(db, rid)
        jobs = dict(db.execute("SELECT target,state FROM jobs WHERE request_id=?", (rid,)).fetchall())
        if request["process"] == "admission":
            for team, dependencies in ADMISSION.items():
                if team not in jobs and all(jobs.get(dep) == "applied" for dep in dependencies):
                    self.enqueue(db, rid, team)
            complete = all(jobs.get(team) == "applied" for team in ADMISSION)
        else:
            complete = True
        if complete and request["state"] != "completed":
            self.move(db, request, "completed")
            self.enqueue(db, rid, "notification")

    def recover(self, rid, data):
        shape(data, {"target"})
        target = token(data["target"])
        with self.transaction() as db:
            request = self.request(db, rid)
            job = db.execute("SELECT * FROM jobs WHERE request_id=? AND target=?",
                             (rid, target)).fetchone()
            if not job or job["state"] != "quarantined" or job["round"] >= 1:
                raise Problem(409, "recovery_not_available")
            db.execute("UPDATE jobs SET state='queued',attempts=0,round=round+1,available=? WHERE id=?",
                       (self.clock(), job["id"]))
            self.event(db, rid, "manual_recovery", target=target, role="operator")
            other = db.execute("""
                SELECT 1 FROM jobs WHERE request_id=? AND state='quarantined'
                AND target NOT IN ('notification','sla-alert')
            """, (rid,)).fetchone()
            if request["state"] == "blocked" and not other:
                self.move(db, request, "in_progress")
            return {"id": rid, "target": target, "jobState": "queued"}

    def history(self, rid):
        with self.transaction() as db:
            request = dict(self.request(db, rid))
            public = {field: request[field] for field in ("id", "process", "kind", "state",
                                                          "created", "due", "ended")}
            public["jobs"] = [dict(row) for row in db.execute(
                "SELECT id,target,state,attempts,round,receipt FROM jobs WHERE request_id=? ORDER BY rowid",
                (rid,))]
            public["events"] = [
                {"seq": row["seq"], "at": row["at"], "event": row["event"], **json.loads(row["detail"])}
                for row in db.execute("SELECT * FROM events WHERE request_id=? ORDER BY seq", (rid,))
            ]
            return public
