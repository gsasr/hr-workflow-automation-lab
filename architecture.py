"""Executable reference architecture. Temporary stores, no remote dispatch."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab.ledger import Ledger
from lab.server import Destination
from governance import ROOT, check
from lifecycle import assess, drill, read, PUBLIC
from monitor import PUBLIC as PREVIOUS
from equity import verify, PUBLIC as EQUITY
from review import queues

SNAPSHOT = ROOT / "site/architecture.json"
CASES = {
    "waiting": ("movement", "transfer", None),
    "approved": ("movement", "transfer", ("approver", "approve", "policy-met")),
    "rejected": ("movement", "transfer", ("approver", "reject", "policy-denied")),
    "admission": ("admission", "hire", None),
    "blocked": ("admission", "hire", None),
    "recovered": ("admission", "hire", None),
    "certificate": ("service", "certificate", None),
    "lost_receipt": ("service", "cost-center", None),
    "review": ("service", "other", ("reviewer", "route-records", "reviewed")),
}


def simulate(name):
    process, kind, decision = CASES[name]
    now = [1000]
    with TemporaryDirectory() as tmp:
        control = Ledger(Path(tmp) / "control.sqlite", clock=lambda: now[0])
        destination = Destination(Path(tmp) / "effects.sqlite")
        request = dict(key="demo-01", process=process, kind=kind, subject="SYN-0001", unit="NORTH")
        if process != "service":
            request["area"] = "OPS"
        rid = control.submit(request)["id"]
        steps = []

        def log(event, target=""):
            steps.append([event, target, control.history(rid)["state"],
                          len(destination.history(rid)["effects"])])

        log("submit")
        if decision:
            role, choice, reason = decision
            check(not control.history(rid)["jobs"], "premature task")
            control.decide(rid, dict(decision=choice, reason=reason), role)
            log(choice, role)
        attempts = Counter()
        for _ in range(18):
            job = control.claim(process)
            if not job["claimed"]:
                if name == "recovered" and control.history(rid)["state"] == "blocked":
                    control.recover(rid, {"target": "it"})
                    log("recover", "it")
                    continue
                break
            target = job["target"]
            attempts[target] += 1
            finish = dict(jobId=job["jobId"], lease=job["lease"])
            if name in ("blocked", "recovered") and target == "it" and attempts[target] <= 3:
                control.finish(dict(finish, outcome="unavailable"))
                log("unavailable", target)
                now[0] += 2
                continue
            effect = destination.apply({k: job[k] for k in ("jobId", "requestId", "target")})
            if name == "lost_receipt" and target == "finance" and attempts[target] == 1:
                control.finish(dict(finish, outcome="timeout"))
                log("timeout", target)
                now[0] += 2
                continue
            control.finish(dict(finish, outcome="ok", receipt=effect["receipt"]))
            log("reconciled" if effect["duplicate"] else "confirmed", target)
        else:
            raise RuntimeError("dispatch bound exceeded")
        history = control.history(rid)
        effects = destination.history(rid)["effects"]
        targets = [x["target"] for x in effects]
        check(len(targets) == len(set(targets)), "duplicate effect")
        check({j["receipt"] for j in history["jobs"] if j["state"] == "applied"} ==
              {e["receipt"] for e in effects}, "unreconciled receipt")
        return dict(process=process, state=history["state"], attempts=dict(attempts),
                    targets=targets, steps=steps)


def assurance():
    # Evidence only. This function never receives either operational database.
    equity = verify(EQUITY)["summary"]
    governance = read(ROOT / "site/governance-results.json")
    incidents = [drill(f, "approve") for f in ("pause", "timeout", "decision")]
    check(all(i["stage"] == "locked" and i["active"] == "v1" for i in incidents), "rollback")
    return dict(support=Counter(q for _, q in queues(governance))["support"],
                candidates={v: assess(read(p), v)["status"] for v, p in (("v2", PREVIOUS), ("v3", PUBLIC))},
                rollbacks=len(incidents),
                differences={k: len(p["divergent"]) for k, p in equity["pairs"].items()},
                incomplete=len(equity["minimal"]["wrong_send"]),
                use="synthetic_only")


def snapshot():
    return {"scenarios": {key: simulate(key) for key in CASES}, "assurance": assurance()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        check(snapshot() == read(SNAPSHOT), "published architecture evidence differs")
        print("9 scenarios and governance evidence verified")
    else:
        print(json.dumps(simulate(args.case) if args.case else snapshot(), indent=1))
