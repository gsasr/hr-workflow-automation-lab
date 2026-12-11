"""Two independent loopback REST services, each with its own SQLite database."""

import argparse
import hmac
import json
import os
import sqlite3
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .ledger import ADMISSION, SERVICES, UUID_PATTERN, Ledger, Problem, shape, token

TARGETS = set(ADMISSION) | set(SERVICES.values()) | {"notification", "movement-register", "sla-alert"}
MAX_BODY = 2048


class Destination:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS effects (
                    id TEXT PRIMARY KEY, request_id TEXT NOT NULL, target TEXT NOT NULL,
                    receipt TEXT NOT NULL, UNIQUE(request_id,target)
                );
                CREATE TABLE IF NOT EXISTS faults (target TEXT PRIMARY KEY, mode TEXT NOT NULL);
            """)

    def set_fault(self, data):
        shape(data, {"target", "mode"})
        target, mode = token(data["target"]), token(data["mode"])
        if target not in TARGETS or mode not in {"clear", "unavailable", "timeout-after-commit"}:
            raise Problem(422, "invalid_fault")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO faults VALUES(?,?) ON CONFLICT(target) DO UPDATE SET mode=excluded.mode",
                       (target, mode))
        return {"target": target, "mode": mode}

    def apply(self, data):
        shape(data, {"jobId", "requestId", "target"})
        job, rid, target = (token(data[k]) for k in ("jobId", "requestId", "target"))
        if target not in TARGETS or not UUID_PATTERN.fullmatch(job) or not UUID_PATTERN.fullmatch(rid):
            raise Problem(422, "invalid_effect")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT request_id,target,receipt FROM effects WHERE id=?", (job,)).fetchone()
            if existing:
                if existing[:2] != (rid, target):
                    raise Problem(409, "effect_conflict")
                return {"receipt": existing[2], "duplicate": True}
            fault = db.execute("SELECT mode FROM faults WHERE target=?", (target,)).fetchone()
            if fault == ("unavailable",):
                raise Problem(503, "synthetic_dependency_unavailable")
            receipt = f"rcpt-{job}"
            try:
                db.execute("INSERT INTO effects VALUES(?,?,?,?)", (job, rid, target, receipt))
            except sqlite3.IntegrityError as error:
                raise Problem(409, "effect_conflict") from error
        if fault == ("timeout-after-commit",):
            time.sleep(3)
        return {"receipt": receipt, "duplicate": False}

    def history(self, rid):
        if not UUID_PATTERN.fullmatch(rid):
            raise Problem(422, "invalid_request_id")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            effects = db.execute("SELECT id,target,receipt FROM effects WHERE request_id=? ORDER BY rowid",
                                 (rid,)).fetchall()
            return {"effects": [dict(effect) for effect in effects]}


def handler(service, secrets):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def auth(self, role):
            supplied = self.headers.get("Authorization", "")
            expected = f"Bearer {secrets[role]}"
            if not hmac.compare_digest(supplied.encode(), expected.encode()):
                raise Problem(401, "unauthorized")

        def body(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise Problem(400, "invalid_length") from error
            if length > MAX_BODY:
                raise Problem(413, "payload_too_large")
            if length <= 0 or self.headers.get("Transfer-Encoding"):
                raise Problem(400, "invalid_length")
            if self.headers.get_content_type() != "application/json":
                raise Problem(415, "json_required")
            self.connection.settimeout(5)
            try:
                return json.loads(self.rfile.read(length), object_pairs_hook=unique_keys)
            except (ValueError, UnicodeError, TimeoutError, RecursionError) as error:
                raise Problem(400, "malformed_json") from error

        def send(self, status, data):
            payload = json.dumps(data, allow_nan=False).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except (ConnectionError, TimeoutError):
                pass

        def dispatch(self):
            route = self.path.split("/")[1:]
            if self.path == "/health" and self.command == "GET":
                return 200, {"ok": True}
            if isinstance(service, Destination):
                if route == ["effects"] and self.command == "POST":
                    self.auth("worker")
                    return 200, service.apply(self.body())
                if route == ["faults"] and self.command == "POST":
                    self.auth("operator")
                    return 200, service.set_fault(self.body())
                if len(route) == 2 and route[0] == "effects" and self.command == "GET":
                    self.auth("operator")
                    return 200, service.history(route[1])
            else:
                if route == ["requests"] and self.command == "POST":
                    self.auth("operator")
                    result = service.submit(self.body())
                    return (200 if result["duplicate"] else 201), result
                if len(route) == 2 and route[0] == "requests" and self.command == "GET":
                    self.auth("operator")
                    return 200, service.history(route[1])
                if len(route) == 3 and route[0] == "requests" and self.command == "POST":
                    rid, action = route[1:]
                    if action in {"approver", "reviewer"}:
                        self.auth(action)
                        return 200, service.decide(rid, self.body(), action)
                    if action == "recover":
                        self.auth("operator")
                        return 200, service.recover(rid, self.body())
                if len(route) == 2 and route[0] == "claim" and self.command == "POST":
                    self.auth("worker")
                    shape(self.body(), set())
                    return 200, service.claim(route[1])
                if route == ["finish"] and self.command == "POST":
                    self.auth("worker")
                    return 200, service.finish(self.body())
            raise Problem(404, "unknown_route")

        def handle_request(self):
            try:
                status, result = self.dispatch()
                self.send(status, result)
            except Problem as error:
                self.send(error.status, {"error": error.code})
            except sqlite3.Error:
                self.send(503, {"error": "storage_unavailable"})

        do_POST = handle_request
        do_GET = handle_request

    return Handler


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=("ledger", "destination"))
    parser.add_argument("--runtime", type=Path, default=Path(".runtime/session"))
    args = parser.parse_args()
    roles = ("worker", "operator", "approver", "reviewer")
    secrets = {role: os.environ[f"HRLAB_{role.upper()}"] for role in roles}
    if min(map(len, secrets.values())) < 32 or len(set(secrets.values())) != len(roles):
        parser.error("Configure four distinct random role keys, each at least 32 characters")
    args.runtime.mkdir(parents=True, exist_ok=True)
    service_type, port = (Ledger, 8765) if args.service == "ledger" else (Destination, 8766)
    service = service_type(args.runtime / f"{args.service}.sqlite")
    with ThreadingHTTPServer(("127.0.0.1", port), handler(service, secrets)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
