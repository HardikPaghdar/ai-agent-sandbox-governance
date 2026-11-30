from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="AI Agent Sandbox & Governance", version="1.0.0",
              description="Policy checks, approval gates, and audit events for simulated agent tools.")

class Decision(str, Enum):
    allowed = "allowed"
    pending_approval = "pending_approval"
    denied = "denied"

class ActionRequest(BaseModel):
    actor: str = Field(min_length=2, max_length=80)
    tool: str = Field(min_length=2, max_length=80)
    operation: str = Field(min_length=2, max_length=80)
    resource: str = Field(min_length=1, max_length=200)
    payload: dict[str, Any] = Field(default_factory=dict)
    reason: str = Field(min_length=5, max_length=500)

class ApprovalRequest(BaseModel):
    reviewer: str = Field(min_length=2, max_length=80)
    decision: str
    note: str = Field(default="", max_length=500)

POLICIES = {
    "crm.read": {"tools": ["crm"], "operations": ["read"], "approval": False},
    "crm.update": {"tools": ["crm"], "operations": ["update"], "approval": True},
    "email.draft": {"tools": ["email"], "operations": ["draft"], "approval": False},
    "email.send": {"tools": ["email"], "operations": ["send"], "approval": True},
    "files.read": {"tools": ["files"], "operations": ["read"], "approval": False},
}
BLOCKED_OPERATIONS = {"delete_all", "exfiltrate", "disable_audit"}
actions: dict[str, dict[str, Any]] = {}
audit_events: list[dict[str, Any]] = []

def record(event_type: str, action_id: str, details: dict[str, Any]) -> None:
    audit_events.append({
        "event_id": str(uuid4()), "action_id": action_id,
        "event_type": event_type, "timestamp": datetime.now(timezone.utc).isoformat(),
        "details": details,
    })

def evaluate_policy(req: ActionRequest) -> tuple[Decision, list[str]]:
    reasons: list[str] = []
    if req.operation.lower() in BLOCKED_OPERATIONS:
        return Decision.denied, ["Operation is explicitly blocked by policy."]
    key = f"{req.tool}.{req.operation}"
    policy = POLICIES.get(key)
    if not policy or req.tool not in policy["tools"] or req.operation not in policy["operations"]:
        return Decision.denied, ["No policy grants this tool and operation combination."]
    reasons.append(f"Matched policy: {key}")
    if policy["approval"]:
        reasons.append("This operation requires a human approval decision.")
        return Decision.pending_approval, reasons
    reasons.append("Read/draft operation is allowed by the demo policy.")
    return Decision.allowed, reasons

@app.get("/health")
def health():
    return {"status": "ok", "service": "agent-sandbox-governance"}

@app.get("/api/policies")
def get_policies():
    return {"policies": POLICIES, "blocked_operations": sorted(BLOCKED_OPERATIONS)}

@app.post("/api/actions")
def request_action(req: ActionRequest):
    decision, reasons = evaluate_policy(req)
    action_id = f"ACT-{uuid4().hex[:10].upper()}"
    item = {
        "action_id": action_id, "request": req.model_dump(),
        "decision": decision.value, "reasons": reasons,
        "review": None, "execution": "simulated_only",
    }
    actions[action_id] = item
    record("action_requested", action_id, {"tool": req.tool, "operation": req.operation,
                                           "resource": req.resource, "decision": decision.value})
    return item

@app.post("/api/actions/{action_id}/approval")
def decide_action(action_id: str, req: ApprovalRequest):
    item = actions.get(action_id)
    if not item:
        raise HTTPException(status_code=404, detail="Action not found")
    if item["decision"] != Decision.pending_approval.value:
        raise HTTPException(status_code=409, detail="Action is not awaiting approval")
    if req.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=422, detail="decision must be approved or rejected")
    item["review"] = req.model_dump()
    item["decision"] = Decision.allowed.value if req.decision == "approved" else Decision.denied.value
    record("approval_recorded", action_id, req.model_dump())
    return item

@app.get("/api/actions")
def list_actions():
    return {"items": list(actions.values())}

@app.get("/api/audit")
def get_audit():
    return {"events": audit_events, "count": len(audit_events)}
