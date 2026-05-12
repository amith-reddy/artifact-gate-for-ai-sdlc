import re

from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_metrics_endpoint_exposes_ticket_counters() -> None:
    app_client = client()
    app_client.get("/projects/proj-alpha/tickets")
    app_client.post(
        "/tickets",
        json={
            "project_id": "proj-alpha",
            "title": "Metrics check",
            "description": "Increment writes",
            "created_by": "user-1",
        },
    )

    response = app_client.get("/metrics")

    assert response.status_code == 200
    text = response.text
    assert re.search(r"^issue_tracker_ticket_reads_total\s+1(?:\.0)?$", text, re.MULTILINE)
    assert re.search(r"^issue_tracker_ticket_writes_total\s+1(?:\.0)?$", text, re.MULTILINE)
