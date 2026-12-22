"""In-memory role simulation. No real identity, notification or HR action."""
import argparse
import json
from equity import PLAN, PUBLIC, check, verify

REASONS = ("duration", "purpose", "inconsistent")
DECISIONS = {"complete": "route", "no_end": "clarify", "no_purpose": "clarify", "uncertain": "hold"}


class Appeal:
    def __init__(self, key, path=PUBLIC):
        data = verify(path)
        check(key in [r[0] for r in PLAN["cases"]], "unknown case")
        self.key = key
        self.original = next(r[5] for r in data["rows"] if r[:2] == [key, "minimal"])
        self.state = "initial"
        self.record = []

    def submit(self, reason):
        check(self.state == "initial" and reason in REASONS, "invalid submission")
        self.state = "on_hold"
        self.record.append(dict(role="requester", event="contested", reason=reason))
        return self.packet()

    def packet(self):
        check(self.state == "on_hold", "no open review")
        return dict(case=self.key, text=next(c[2] for c in PLAN["cases"] if c[0] == self.key),
                    reason=self.record[0]["reason"])

    def resolve(self, role, finding):
        check(self.state == "on_hold", "no open review")
        check(role == "reviewer" and finding in DECISIONS, "reviewer and finding required")
        route = DECISIONS[finding]
        self.state = "escalated" if route == "hold" else ("upheld" if route == self.original else "changed")
        self.record.append(dict(role=role, event=self.state, finding=finding))
        return dict(case=self.key, original=self.original, reviewed=route, status=self.state,
                    history=list(self.record), automatic_approval=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case")
    parser.add_argument("reason", choices=REASONS)
    args = parser.parse_args()
    appeal = Appeal(args.case)
    print(json.dumps(appeal.submit(args.reason), ensure_ascii=False))
    choice = input("Revisão simulada [complete/no_end/no_purpose/uncertain, Enter mantém suspensão]: ").strip()
    if choice:
        print(json.dumps(appeal.resolve("reviewer", choice), indent=2))
