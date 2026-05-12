from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_status_change_creates_audit_event() -> None:
    app_client = client()
    response = app_client.patch(
        "/tickets/ticket-1/status",
        json={"status": "in_progress", "actor": "user-1"},
    )
    assert response.status_code == 200

    audit_response = app_client.get("/tickets/ticket-1/audit-events")
    assert audit_response.status_code == 200
    events = audit_response.json()
    assert events[-1]["action"] == "status_changed:open->in_progress"
    assert events[-1]["actor"] == "user-1"


def test_failed_status_update_does_not_create_audit_event() -> None:
    response = client().patch(
        "/tickets/missing/status",
        json={"status": "done", "actor": "user-1"},
    )
    assert response.status_code == 404
