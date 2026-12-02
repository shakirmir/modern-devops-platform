
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "modern-devops-platform"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_devops_endpoint():
    response = client.get("/api/v1/devops")

    assert response.status_code == 200
    assert "Azure" in response.json()["clouds"]
    assert "AWS" in response.json()["clouds"]
