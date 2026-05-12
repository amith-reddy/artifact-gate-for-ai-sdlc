from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_limits_and_offsets_ticket_results() -> None:
    response = client().get(
        "/projects/proj-alpha/tickets",
        params={"limit": 1, "offset": 1},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_sorts_tickets_by_title() -> None:
    response = client().get(
        "/projects/proj-alpha/tickets",
        params={"sort_by": "title", "sort_dir": "desc"},
    )
    assert response.status_code == 200
    titles = [ticket["title"] for ticket in response.json()]
    assert titles == sorted(titles, reverse=True)


def test_rejects_invalid_sort_field() -> None:
    response = client().get(
        "/projects/proj-alpha/tickets",
        params={"sort_by": "created_by"},
    )
    assert response.status_code == 422
