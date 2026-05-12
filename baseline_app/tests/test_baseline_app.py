from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_health_reports_ok() -> None:
    response = client().get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_lists_seeded_projects() -> None:
    response = client().get("/projects")

    assert response.status_code == 200
    projects = response.json()
    assert {project["id"] for project in projects} == {"proj-alpha", "proj-beta"}


def test_lists_tickets_for_project() -> None:
    response = client().get("/projects/proj-alpha/tickets")

    assert response.status_code == 200
    tickets = response.json()
    assert [ticket["id"] for ticket in tickets] == ["ticket-1", "ticket-2"]


def test_creates_ticket_for_existing_project() -> None:
    response = client().post(
        "/tickets",
        json={
            "project_id": "proj-alpha",
            "title": "Add export",
            "description": "Users need CSV export for weekly reports.",
            "created_by": "user-1",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["project_id"] == "proj-alpha"
    assert body["title"] == "Add export"
    assert body["status"] == "open"


def test_updates_ticket_status() -> None:
    response = client().patch("/tickets/ticket-1/status", json={"status": "in_progress"})

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_rejects_invalid_ticket_status() -> None:
    response = client().patch("/tickets/ticket-1/status", json={"status": "blocked"})

    assert response.status_code == 422
