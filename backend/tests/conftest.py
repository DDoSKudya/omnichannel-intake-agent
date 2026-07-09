import pytest
from fastapi.testclient import TestClient

from app.core.db import check_database
from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def pytest_runtest_setup(item: pytest.Item) -> None:
    if item.get_closest_marker("requires_db") and not check_database():
        pytest.skip("PostgreSQL is not available")
