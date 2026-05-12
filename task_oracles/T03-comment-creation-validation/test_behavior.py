from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_creates_comment_for_existing_ticket_and_user() -> None:
    response = client().post(
        "/tickets/ticket-1/comments",
        json={"body": "Confirmed in staging.", "created_by": "user-1"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["ticket_id"] == "ticket-1"
    assert body["body"] == "Confirmed in staging."
    assert body["created_by"] == "user-1"


def test_rejects_empty_comment_body() -> None:
    response = client().post(
        "/tickets/ticket-1/comments",
        json={"body": "", "created_by": "user-1"},
    )
    assert response.status_code == 422


def test_rejects_missing_ticket_or_user() -> None:
    missing_ticket = client().post(
        "/tickets/missing/comments",
        json={"body": "hello", "created_by": "user-1"},
    )
    missing_user = client().post(
        "/tickets/ticket-1/comments",
        json={"body": "hello", "created_by": "missing"},
    )
    assert missing_ticket.status_code == 404
    assert missing_user.status_code == 404
