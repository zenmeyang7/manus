from fastapi.testclient import TestClient
from app.main import app
import pytest

@pytest.fixture(scope="session")
def client()->TestClient:
    with TestClient(app) as c:
        yield c