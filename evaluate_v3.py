"""Repeat the frozen paired benchmark with V3 in the challenger slot."""
import argparse
import asyncio
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile

import monitor
from governance import ROOT, check

REGISTRY = ROOT / "site/prompts.json"
PUBLIC = ROOT / "site/v3.json"


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest():
    return {p.name: digest(p) for p in (REGISTRY, ROOT / "evaluate_v3.py", monitor.PUBLIC)}


def evaluate(model, output):
    import orchestration as o
    reg = json.loads(REGISTRY.read_text(encoding="utf8"))
    check(reg["model"] == o.MODEL_SHA and reg["analyst"] == o.ROLES["analyst"], "model or analyst")
    check(reg["reviewers"]["v1"] == o.ROLES["reviewer"], "reference")
    check(reg["reviewers"]["v2"] == monitor.SPEC["reviewer_v2"], "prior candidate")
    check(output.resolve() not in (monitor.PUBLIC, PUBLIC, REGISTRY), "use a separate runtime file")
    # Only the in-process challenger changes. Keep the original files untouched.
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "paired.json"
        prior = monitor.SPEC
        try:
            monitor.SPEC = dict(prior, reviewer_v2=reg["reviewers"]["v3"])
            with contextlib.redirect_stdout(io.StringIO()):
                asyncio.run(monitor.collect(model, raw))
        finally:
            monitor.SPEC = prior
        data = json.loads(raw.read_text(encoding="utf8"))
    data["manifest"] = manifest()
    for row in data["rows"]:
        if row[1] == "v2":
            row[1] = "v3"
    data["summary"]["v3"] = data["summary"].pop("v2")
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(data, separators=(",", ":")).replace("],[", "],\n[") + "\n", encoding="utf8")
    print(data["summary"]["v3"], data["summary"]["criteria"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / ".runtime/v3.json")
    args = parser.parse_args()
    evaluate(args.model, args.output)
