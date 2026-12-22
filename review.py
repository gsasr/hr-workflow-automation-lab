"""Read-only queue assignment for a verified synthetic run. No outbound actions."""
import argparse
import json
from collections import Counter
from governance import ROOT, summarize, check


def owner(gate, analyst, reviewer, route):
    if gate == "unavailable" or "error" in (analyst, reviewer):
        return "support"
    return {"route": "hrbp", "block": "control", "clarify": "requester"}[route]


def queues(report):
    check(summarize(report) == report["summary"], "unverified metrics")
    rows = []
    for key, mode, gate, first, second, action, *_ in report["traces"]:
        if mode == "team":
            rows.append((key, owner(gate, first, second, action)))
    for fault, gate, first, second, action, *_ in report["faults"]:
        queue = owner(gate, first, second, action)
        check(queue == "support", "technical failure assigned to requester")
        rows.append((fault, queue))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("report", nargs="?", type=str, default=str(ROOT / "site/governance-results.json"))
    args = parser.parse_args()
    with open(args.report, encoding="utf8") as source:
        result = queues(json.load(source))
    print(json.dumps({"by_case": dict(result), "counts": Counter(q for _, q in result)}, indent=2))
