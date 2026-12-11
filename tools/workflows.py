"""Generate deterministic n8n import files. Runtime credentials are supplied separately."""

import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESSES = {"movement": "Organizational movement", "admission": "Admission readiness",
             "service": "HR service desk"}
WORKER = {"id": "hrlabWorkerCred01", "name": "HR Lab worker"}
DISPATCH = {"id": "hrlabDispatch001", "name": "HR Lab dispatcher"}


def workflow(process, title):
    def node(label, kind, version, x, parameters, **extra):
        return {
            "parameters": parameters, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"hrlab/{process}/{label}")),
            "name": label, "type": f"n8n-nodes-base.{kind}", "typeVersion": version,
            "position": [x, 0], **extra,
        }

    def request(label, url, body, x, options=None, **extra):
        return node(label, "httpRequest", 4.2, x, {
            "method": "POST", "url": url, "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth", "sendBody": True, "specifyBody": "json",
            "jsonBody": body, "options": options or {"timeout": 3000},
        }, credentials={"httpHeaderAuth": WORKER}, **extra)

    nodes = [
        node("Dispatch tick", "webhook", 2, 0, {
            "httpMethod": "POST", "path": f"hrlab-{process}", "authentication": "headerAuth",
            "responseMode": "lastNode", "options": {},
        }, credentials={"httpHeaderAuth": DISPATCH}, webhookId=f"hrlab-{process}"),
        request("Claim durable job", f"http://127.0.0.1:8765/claim/{process}", "{}", 240),
        node("Job available?", "if", 2.2, 480, {
            "conditions": {
                "options": {"caseSensitive": True, "typeValidation": "strict", "version": 2},
                "combinator": "and",
                "conditions": [{
                    "id": "claimed", "leftValue": "={{ $json.claimed }}", "rightValue": "",
                    "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                }],
            },
            "options": {},
        }),
        request("Apply synthetic effect", "http://127.0.0.1:8766/effects",
                "={{ { jobId: $json.jobId, requestId: $json.requestId, target: $json.target } }}",
                720, {"timeout": 1000, "response": {"response": {"fullResponse": True, "neverError": True}}},
                onError="continueRegularOutput"),
        request("Reconcile outcome", "http://127.0.0.1:8765/finish",
                "={{ { jobId: $('Claim durable job').first().json.jobId,"
                " lease: $('Claim durable job').first().json.lease,"
                " outcome: $json.statusCode === 200 ? 'ok' :"
                " /timed?\\s*out|timeout|ETIMEDOUT|ECONNABORTED/i.test(JSON.stringify($json.error || '')) ?"
                " 'timeout' : $json.statusCode >= 400 && $json.statusCode < 500 ?"
                " 'destination-rejected' : 'unavailable',"
                " receipt: $json.body?.receipt || '' } }}", 960),
    ]
    idle = node("Queue is idle", "noOp", 1, 720, {})
    idle["position"][1] = 180
    connections = {
        a["name"]: {"main": [[{"node": b["name"], "type": "main", "index": 0}]]}
        for a, b in zip(nodes, nodes[1:])
    }
    connections["Job available?"]["main"].append([{"node": idle["name"], "type": "main", "index": 0}])
    return {
        "id": f"hrlab{process.title()}01", "name": f"HR Lab | {title}", "active": False,
        "nodes": [*nodes, idle], "pinData": {}, "connections": connections,
        "settings": {"executionOrder": "v1", "saveDataErrorExecution": "all", "saveDataSuccessExecution": "all"},
    }


if __name__ == "__main__":
    for process, title in PROCESSES.items():
        path = ROOT / "workflows" / f"{process}.json"
        path.write_text(json.dumps(workflow(process, title), indent=2) + "\n", encoding="utf-8")
