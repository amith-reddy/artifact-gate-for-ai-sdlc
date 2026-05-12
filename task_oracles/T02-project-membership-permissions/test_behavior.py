from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_allows_project_member_to_list_tickets() -> None:
    response = client().get("/projects/proj-alpha/tickets", params={"user_id": "user-1"})
    assert response.status_code == 200


def test_rejects_non_member_ticket_list_access() -> None:
    response = client().get("/projects/proj-alpha/tickets", params={"user_id": "user-2"})
    assert response.status_code == 403
    assert response.json()["detail"] == "Project membership required"


def test_rejects_unknown_user_for_protected_access() -> None:
    response = client().get("/projects/proj-alpha/tickets", params={"user_id": "missing"})
    assert response.status_code == 404
