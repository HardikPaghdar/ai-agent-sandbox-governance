from fastapi.testclient import TestClient
from app.main import app, actions, audit_events

client = TestClient(app)

def setup_function():
    actions.clear()
    audit_events.clear()

def test_read_action_is_allowed():
    response = client.post("/api/actions", json={
        "actor":"demo-agent", "tool":"crm", "operation":"read",
        "resource":"customer/100", "reason":"Retrieve account status"
    })
    assert response.status_code == 200
    assert response.json()["decision"] == "allowed"

def test_sensitive_action_waits_for_approval():
    response = client.post("/api/actions", json={
        "actor":"demo-agent", "tool":"email", "operation":"send",
        "resource":"customer/100", "reason":"Send approved service update"
    })
    body = response.json()
    assert body["decision"] == "pending_approval"
    approved = client.post(f"/api/actions/{body['action_id']}/approval", json={
        "reviewer":"ops-lead", "decision":"approved", "note":"Reviewed recipient and content"
    })
    assert approved.status_code == 200
    assert approved.json()["decision"] == "allowed"

def test_unlisted_operation_is_denied():
    response = client.post("/api/actions", json={
        "actor":"demo-agent", "tool":"crm", "operation":"delete_all",
        "resource":"customers", "reason":"Cleanup request"
    })
    assert response.json()["decision"] == "denied"

def test_audit_event_is_created():
    client.post("/api/actions", json={
        "actor":"demo-agent", "tool":"files", "operation":"read",
        "resource":"reports/q4", "reason":"Read quarterly report"
    })
    assert client.get("/api/audit").json()["count"] == 1
