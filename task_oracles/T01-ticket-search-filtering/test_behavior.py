from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_filters_tickets_by_status() -> None:
    app_client = client()
    update = app_client.patch("/tickets/ticket-1/status", json={"status": "done"})
    assert update.status_code == 200

    response = app_client.get("/projects/proj-alpha/tickets", params={"status": "open"})

    assert response.status_code == 200
    assert {ticket["id"] for ticket in response.json()} == {"ticket-2"}
    assert {ticket["status"] for ticket in response.json()} == {"open"}


def test_searches_ticket_title_and_description() -> None:
    response = client().get("/projects/proj-alpha/tickets", params={"search": "audit"})
    assert response.status_code == 200
    titles = {ticket["title"] for ticket in response.json()}
    assert titles == {"Improve audit trail"}


def test_unfiltered_ticket_list_still_returns_project_tickets() -> None:
    response = client().get("/projects/proj-alpha/tickets")
    assert response.status_code == 200
    assert len(response.json()) == 2
