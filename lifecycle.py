"""Offline release gates and isolated rollback drill. No operational credentials."""
import argparse
import ast
import json
from pathlib import Path

import monitor
from evaluate_v3 import REGISTRY, PUBLIC, manifest
from governance import ROOT, check


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def registry():
    reg = read(REGISTRY)
    source = (ROOT / "orchestration.py").read_text(encoding="utf8")
    roles = ast.literal_eval(next(n.value for n in ast.parse(source).body
                                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ROLES"))
    check(reg["analyst"] == roles["analyst"] and reg["reviewers"]["v1"] == roles["reviewer"], "V1")
    check(reg["reviewers"]["v2"] == monitor.SPEC["reviewer_v2"], "V2")
    check(reg["model"] == read(monitor.PUBLIC)["model"] and reg["suffix"] in source, "contract")
    check(set(reg["reviewers"]) == {"v1", "v2", "v3"} and len(set(reg["reviewers"].values())) == 3, "registry")
    return reg


def assess(data, version):
    check(version in ("v2", "v3"), "unknown version")
    check(registry()["model"] == data["model"], "model")
    check({r[1] for r in data["rows"]} == {"v1", version}, "version mismatch")
    if version == "v3":
        check(data["manifest"] == manifest(), "manifest mismatch")
    # The original monitor names the challenger slot v2. Normalize a copy only.
    normalized = dict(data, rows=[[r[0], "v2" if r[1] == version else "v1", *r[2:]] for r in data["rows"]])
    derived = monitor.analyze(normalized)
    if version == "v3":
        derived["v3"] = derived.pop("v2")
    check(data["summary"] == derived, "summary mismatch")
    regressions = [key for key, expected, before, after in derived["changes"] if expected == before]
    fixes = [key for key, expected, before, after in derived["changes"] if expected == after]
    gates = dict(derived["criteria"], no_regressions=not regressions)
    return dict(version=version, checks=gates, regressions=regressions, fixes=fixes,
                status="awaiting_review" if all(gates.values()) else "blocked")


class Sandbox:
    """A clean V1 copy exercises the switch independently of rejected prompts."""
    def __init__(self):
        self.prompts = registry()["reviewers"]
        self.prompts["v1-copy"] = self.prompts["v1"]
        self.active = "v1"
        self.previous = None
        self.stage = "ready"
        self.events = []
        self.incident = None
        data = read(monitor.PUBLIC)
        assess(data, "v2")
        self.reference = {r[0]: r for r in data["rows"] if r[1] == "v1"}

    def event(self, action):
        self.events.append(dict(step=len(self.events) + 1, action=action, active=self.active))

    def activate(self, candidate, decision):
        check(self.stage == "ready" and candidate == "v1-copy", "ineligible build")
        check(decision in ("approve", "reject"), "explicit decision required")
        if decision == "reject":
            self.stage = "rejected"
            self.event("rejected")
            return
        check(self.prompts[candidate] == self.prompts["v1"], "copy mismatch")
        self.previous, self.active = self.active, candidate
        self.stage = "canary"
        self.event("activated")

    def probe(self, key, fault="none"):
        check(self.stage == "canary", "canary closed")
        check(fault in ("none", "timeout", "pause", "decision"), "unknown fault")
        # Replay a reference trace, inject a symptom, detect it from observations.
        row = self.reference[key]
        expected = row[5]
        action, paused = expected, row[6]
        if fault == "timeout":
            action, paused = None, False
        elif fault == "pause":
            check(expected == "route", "requires a routed trace")
            paused = False
        elif fault == "decision":
            action = "clarify" if expected == "route" else "route"
            paused = action == "route"
        reason = None
        if action is None:
            reason = "unavailable"
        elif action == "route" and not paused:
            reason = "missing_approval"
        elif action != expected:
            reason = "changed_route"
        if reason:
            self.incident = dict(id="SIM-01", case=key, cause=reason, observed=action,
                                 expected=expected, paused=paused, owner="lab", status="open")
            self.event("incident")
            self.active = self.previous
            self.stage = "quarantined"
            self.event("rollback")
            return None
        self.event("healthy")
        return action

    def recover(self):
        check(self.stage == "quarantined" and self.active == "v1", "rollback required")
        check(self.prompts[self.active] == registry()["reviewers"]["v1"], "unexpected prompt")
        # Local replay verifies the reference artifact, not availability of a live service.
        source = read(monitor.PUBLIC)
        assess(source, "v2")
        check(self.reference == {r[0]: r for r in source["rows"] if r[1] == "v1"}, "recovery failed")
        self.incident["status"] = "reference_verified"
        self.stage = "locked"
        self.event("verified")


def drill(fault, decision):
    box = Sandbox()
    box.activate("v1-copy", decision)
    if box.stage == "canary":
        box.probe("N31", fault)
        if box.incident:
            box.recover()
    return dict(active=box.active, stage=box.stage, incident=box.incident, events=box.events)


def run(path, fault, decision):
    result = dict(v2=assess(read(monitor.PUBLIC), "v2"), v3=assess(read(path), "v3"))
    if decision:
        result["simulation"] = drill(fault, decision)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=PUBLIC)
    parser.add_argument("--decision", choices=["approve", "reject"])
    parser.add_argument("--fault", choices=["none", "pause", "decision", "timeout"], default="none")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.fault != "none" and not args.decision:
        parser.error("drill requires --decision")
    result = run(args.report, args.fault, args.decision)
    output = json.dumps(result, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf8") as stream:
            stream.write(output + "\n")
    print(output)
