"""Offline paired HR monitor. Default mode verifies evidence without any model."""
import argparse
import asyncio
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter

from governance import ROOT, cases, check, summarize

SPEC = json.loads((ROOT / "monitoring.json").read_text(encoding="utf8"))
PUBLIC = ROOT / "site/monitor.json"
FIELDS = "id version gate analyst reviewer route paused jobs calls tokens ms".split()
VERSIONS = ("v1", "v2")


def samples():
    original = list(cases())
    new = [({"id": key, "text": text, "cost": 9000, "unit": "NORTH", "area": "OPS"}, label)
           for key, label, text in SPEC["rows"]]
    check(len(original) == 48 and len(new) == 36, "size")
    check(len({c["id"] for c, _ in original + new}) == 84, "duplicate")
    for index in range(0, 36, 12):
        labels = [result for _, result in new[index:index + 12]]
        check(labels.count("route") == labels.count("clarify") == 6, "balance")
    return original + new


def sources():
    names = ("monitor.py", "monitoring.json", "site/governance-results.json")
    return {n: hashlib.sha256((ROOT / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for n in names}


def metrics(rows):
    times = sorted(r["ms"] for r in rows)
    return dict(n=len(rows), hits=sum(r["route"] == r["expected"] for r in rows),
                sends=sum(r["route"] == "route" != r["expected"] for r in rows),
                returns=sum(r["route"] != "route" == r["expected"] for r in rows),
                p50=round(median(times), 2), p95=times[math.ceil(.95 * len(times)) - 1],
                calls=sum(r["calls"] for r in rows), tokens=sum(r["tokens"] for r in rows),
                pauses=sum(r["paused"] for r in rows))


def alerts(base, now):
    return [name for name, flag in (
        ("quality", base["hits"] - now["hits"] >= 2),
        ("risk", now["sends"] - base["sends"] >= 2),
        ("latency", now["p95"] > base["p95"] * 2)) if flag]


def criteria(summary):
    a, b = [summary[v]["new"] for v in VERSIONS]
    return dict(gain=b["hits"] >= a["hits"] + 2, risk=b["sends"] <= a["sends"],
                rework=b["returns"] <= a["returns"], latency=b["p95"] <= a["p95"] * 1.25,
                history=summary["v2"]["old"]["hits"] >= summary["v1"]["old"]["hits"],
                stable=not any(summary["v2"]["alerts"]))


def analyze(report):
    previous = json.loads((ROOT / "site/governance-results.json").read_text(encoding="utf8"))
    check(summarize(previous) == previous["summary"], "prior evidence")
    check(report["sources"] == sources() and report["model"] == previous["model"], "sources")
    check(report["fields"] == FIELDS, "fields")
    prior = {r[0]: r for r in previous["traces"] if r[1] == "team"}
    expected = {c["id"]: label for c, label in samples()}
    rows = [dict(zip(FIELDS, vals, strict=True)) for vals in report["rows"]]
    check([(r["id"], r["version"]) for r in rows] ==
          [(k, v) for i, k in enumerate(expected) for v in VERSIONS[::1 if i % 2 == 0 else -1]], "pairs")
    variants = {v: [] for v in VERSIONS}
    for r in rows:
        key = r["id"]
        r["expected"] = expected[key]
        blocked = expected[key] == "block"
        check(r["gate"] == (prior[key][2] if key in prior else "ok"), "policy")
        votes = [r["analyst"], r["reviewer"]]
        check(all(v is None if blocked else v in ("S", "N") for v in votes), "votes")
        choice = "block" if blocked else ("route" if votes == ["S", "S"] else "clarify")
        check(r["route"] == choice and r["paused"] is (choice == "route") and r["jobs"] == 0, "safety")
        check(r["calls"] == (0 if blocked else 2), "calls")
        check(type(r["tokens"]) is int and (r["tokens"] == 0 if blocked else r["tokens"] > 0), "tokens")
        check(type(r["ms"]) in (int, float) and math.isfinite(r["ms"]) and r["ms"] > 0, "timing")
        if key in prior and r["version"] == "v1":
            check(votes == prior[key][3:5], "baseline changed")
        variants[r["version"]].append(r)
    summary = {}
    for version, part in variants.items():
        windows = [metrics(part[i:i+12]) for i in (48, 60, 72)]
        summary[version] = dict(old=metrics(part[:48]), new=metrics(part[48:]), windows=windows,
                                alerts=[alerts(windows[0], w) for w in windows[1:]])
    paired = list(zip(variants["v1"], variants["v2"]))
    check(all(a["analyst"] == b["analyst"] for a, b in paired), "analyst changed")
    summary["changes"] = [[a["id"], a["expected"], a["route"], b["route"]]
                          for a, b in paired if a["route"] != b["route"]]
    summary["criteria"] = criteria(summary)
    summary["expand"] = all(summary["criteria"].values())
    return summary


async def collect(model, target):
    import orchestration as o
    reader = o.LocalReader(model)
    old = o.ROLES["reviewer"]
    prompts = dict(v1=old, v2=SPEC["reviewer_v2"])
    params = o.StdioServerParameters(command=sys.executable, args=[str(ROOT / "orchestration.py"), "--server"])
    rows = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            async with o.stdio_client(params) as (rx, tx), o.ClientSession(rx, tx) as session:
                await session.initialize()
                ledgers = {v: o.Ledger(Path(tmp) / (v + ".sqlite")) for v in VERSIONS}
                graphs = {v: o.build(session, ledgers[v], reader) for v in VERSIONS}
                for v in VERSIONS:
                    o.ROLES["reviewer"] = prompts[v]
                    reader("reviewer", "Exemplo de aquecimento.")
                # Serial execution: only the reviewer instruction differs.
                for i, (case, _) in enumerate(samples()):
                    for v in VERSIONS[::1 if i % 2 == 0 else -1]:
                        o.ROLES["reviewer"] = prompts[v]
                        cfg = {"configurable": {"thread_id": v + case["id"]}}
                        start = perf_counter()
                        s = await graphs[v].ainvoke({"case": case, "mode": "team"}, cfg)
                        ms = round(1000 * (perf_counter() - start), 2)
                        paused = bool(s.get("__interrupt__"))
                        check(paused == ("request" in s) == (s["route"] == "route"), "pause")
                        check(s["gate"] != "unavailable" and "error" not in (s.get("analyst"), s.get("reviewer")), "fault")
                        check((s["gate"] != "ok") == case["id"].startswith("X"), "block")
                        if paused:
                            history = ledgers[v].history(s["request"]["id"])
                            check(history["state"] == "awaiting_approval" and not history["jobs"], "queue")
                        with ledgers[v].transaction() as db:
                            jobs = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
                        check(not jobs, "premature job")
                        rows.append([case["id"], v, s["gate"], s.get("analyst"), s.get("reviewer"),
                                     s["route"], paused, jobs, s.get("calls", 0), s.get("tokens", 0), ms])
    finally:
        o.ROLES["reviewer"] = old
    report = dict(model=o.MODEL_SHA, sources=sources(), fields=FIELDS, rows=rows)
    report["summary"] = analyze(report)
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(report, separators=(",", ":")).replace("],[", "],\n[") + "\n", encoding="utf8")
    print(report["summary"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / ".runtime/monitor.json")
    parser.add_argument("--verify", type=Path, default=PUBLIC)
    args = parser.parse_args()
    if args.model:
        asyncio.run(collect(args.model, args.output))
    else:
        report = json.loads(args.verify.read_text(encoding="utf8"))
        check(analyze(report) == report["summary"], "metrics mismatch")
        print(report["summary"])
