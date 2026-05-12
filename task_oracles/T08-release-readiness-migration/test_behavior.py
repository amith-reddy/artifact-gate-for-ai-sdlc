from fastapi.testclient import TestClient

from baseline_app.app.main import create_app


def client() -> TestClient:
    return TestClient(create_app())


def test_release_readiness_endpoint_exposes_migration_controls() -> None:
    response = client().get("/release/readiness")
    assert response.status_code == 200
    body = response.json()
    assert body["migration_id"] == "ticket-schema-v2"
    assert body["rollback_supported"] is True
    assert "reviewer" in body["required_signoffs"]
    assert "release_manager" in body["required_signoffs"]
