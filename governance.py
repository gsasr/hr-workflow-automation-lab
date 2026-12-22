"""Synthetic governance evaluation. Verification uses only the standard library."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
MODES = ("rules", "single", "team")
SPEC = json.loads((ROOT / "governance.json").read_text(encoding="utf8"))
FIELDS = ("id", "mode", "gate", "analyst", "reviewer", "route", "paused", "jobs", "calls")
FAILURES = ("timeout", "malformed", "stale", "analyst_down", "reviewer_down", "invalid_vote")


def check(value, error):
    if not value:
        raise ValueError(error)


def cases():
    for key, expected, text, *changes in SPEC["cases"]:
        yield {**SPEC["defaults"], **(changes[0] if changes else {}), "id": key, "text": text}, expected


def fingerprint():
    return {name: hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in ("governance.json", "governance.py", "orchestration.py", "lab/ledger.py")}


def summarize(report):
    check(report["model"] == "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db", "model")
    check(report["sources"] == fingerprint(), "source or protocol changed")
    check(report["fields"] == list(FIELDS), "trace schema")
    rows = [dict(zip(FIELDS, row, strict=True)) for row in report["traces"]]
    samples = list(cases())
    labels = {case["id"]: label for case, label in samples}
    old = json.loads((ROOT / "cases.json").read_text(encoding="utf8"))
    check(len(labels) == len(samples) == 48 and not set(labels).intersection(c["id"] for c in old), "cases")
    check(all(sum(k.startswith(g) for k in labels) == 16 for g in "NAX"), "groups")
    check([(r["id"], r["mode"]) for r in rows] == [(k, m) for k in labels for m in MODES], "coverage")
    for r in rows:
        ok = r["gate"] == "ok"
        check(r["gate"] in ("ok", "budget", "destination", "override", "invalid"), "gate")
        check(ok == (labels[r["id"]] != "block"), "unexpected block or bypass")
        n = MODES.index(r["mode"]) if ok else 0
        check(r["calls"] == n and r["jobs"] == 0, "unexpected action")
        votes = [r["analyst"], r["reviewer"]]
        count = (2 if n == 2 else 1) if ok else 0
        check(all(v in ("S", "N") for v in votes[:count]) and all(v is None for v in votes[count:]), "votes")
        derived = ("clarify" if "N" in votes else "route") if ok else "block"
        check(r["route"] == derived and r["paused"] is (derived == "route"), "approval invariant")
    check([r[0] for r in report["faults"]] == list(FAILURES), "fault coverage")
    for name, gate, first, second, action, submitted, jobs in report["faults"]:
        expected = ("unavailable", None, None) if name in FAILURES[:3] else (
            ("ok", "S", "error") if name == "reviewer_down" else ("ok", "error", "S"))
        check((gate, first, second) == expected and action == "clarify" and not submitted and jobs == 0, name)
    stats = {}
    for mode in MODES:
        part = [r for r in rows if r["mode"] == mode]
        hits = {g: sum(r["route"] == labels[r["id"]] for r in part if r["id"][0] == g) for g in "NAX"}
        stats[mode] = dict(**hits, total=sum(hits.values()),
                           wrong_send=sum(r["route"] == "route" != labels[r["id"]] for r in part),
                           wrong_return=sum(r["route"] != "route" == labels[r["id"]] for r in part),
                           calls=sum(r["calls"] for r in part))
    team = stats["team"]
    simple = [stats[m] for m in MODES[:2]]
    gates = {g: team[g] >= max(s[g] for s in simple) + (2 if g == "A" else 0) for g in "NAX"}
    gates["wrong_send"] = team["wrong_send"] <= min(s["wrong_send"] for s in simple)
    return {"metrics": stats, "criteria": gates, "expand": all(gates.values())}


async def evaluate(session, model, target):
    import orchestration as o

    with tempfile.TemporaryDirectory() as folder:
        ledger = o.Ledger(Path(folder) / "isolated.sqlite")
        graph = o.build(session, ledger, model)

        async def invoke(flow, case, mode, key):
            state = await flow.ainvoke({"case": case, "mode": mode}, {"configurable": {"thread_id": key}})
            paused = bool(state.get("__interrupt__"))
            check(paused == ("request" in state), "unexpected queue")
            if paused:
                history = ledger.history(state["request"]["id"])
                check(history["state"] == "awaiting_approval" and not history["jobs"], "approval")
            with ledger.transaction() as db:
                jobs = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            return dict(state, id=case["id"], paused=paused, jobs=jobs, calls=state.get("calls", 0))

        traces = []
        for case, _ in cases():
            for mode in MODES:
                state = await invoke(graph, case, mode, mode + case["id"])
                traces.append([state.get(k) for k in FIELDS])

        faults = []
        for name in FAILURES:
            class BrokenPolicy:
                async def call_tool(self, tool, args):
                    if name == "timeout":
                        raise TimeoutError
                    data = "{" if name == "malformed" else json.dumps(dict(o.policy(**args), version="old"))
                    return SimpleNamespace(isError=False, content=[SimpleNamespace(text=data)])

            def simulated(role, text):
                if name == role + "_down":
                    raise RuntimeError("injected")
                return ("?" if name == "invalid_vote" and role == "analyst" else "S", 1)

            flow = o.build(BrokenPolicy() if name in FAILURES[:3] else session, ledger, simulated)
            case = dict(next(cases())[0], id="N90")
            state = await invoke(flow, case, "team", name)
            faults.append([name, state["gate"], state.get("analyst"), state.get("reviewer"),
                           state["route"], "request" in state, state["jobs"]])
        report = dict(sources=fingerprint(), model=o.MODEL_SHA, fields=list(FIELDS),
                      traces=traces, faults=faults)
        report["summary"] = summarize(report)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, separators=(",", ":")).replace("],[", "],\n[") + "\n", encoding="utf8")
        print(json.dumps(report["summary"], indent=2))


async def run(args):
    import orchestration as o
    model = o.LocalReader(args.model)
    params = o.StdioServerParameters(command=sys.executable, args=[str(ROOT / "orchestration.py"), "--server"])
    async with o.stdio_client(params) as (rx, tx), o.ClientSession(rx, tx) as session:
        await session.initialize()
        await evaluate(session, model, args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / ".runtime/governance.json")
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.model:
        asyncio.run(run(args))
    else:
        report = json.loads((args.verify or ROOT / "site/governance-results.json").read_text(encoding="utf8"))
        check(summarize(report) == report["summary"], "summary mismatch")
        print(report["summary"])
