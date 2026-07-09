import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.requires_db


def test_ready(client: TestClient) -> None:
    response = client.get("/api/v1/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}
