import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "APP_MODE": "mock",
    })

    return app.test_client()


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"UNSEEN AI" in response.data


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200

    result = response.get_json()

    assert result["success"] is True
    assert result["data"]["status"] == "healthy"
    assert result["data"]["mode"] == "mock"


def test_application_info(client):
    response = client.get("/api/info")
    assert response.status_code == 200

    result = response.get_json()

    assert result["data"]["name"] == "UNSEEN AI"
    assert len(result["data"]["features"]) == 6


def test_invalid_endpoint(client):
    response = client.get("/api/invalid")
    assert response.status_code == 404
    assert response.get_json()["success"] is False


def test_invalid_method(client):
    response = client.post("/api/health")
    assert response.status_code == 405
    assert response.get_json()["success"] is False
