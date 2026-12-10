import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    })
    return app.test_client()


def test_valid_chat(client):
    response = client.post("/api/chat", json={
        "message": "Discover my hidden strengths",
        "history": []
    })

    assert response.status_code == 200

    result = response.get_json()

    assert result["success"] is True
    assert result["error"] is None
    assert result["data"]["reply"]
    assert result["data"]["mode"] == "mock"


@pytest.mark.parametrize("message", [
    "",
    "   ",
    None,
    123,
    [],
    {}
])
def test_invalid_messages(client, message):
    response = client.post(
        "/api/chat",
        json={"message": message}
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_missing_message(client):
    response = client.post("/api/chat", json={})
    assert response.status_code == 400


def test_long_message(client):
    response = client.post(
        "/api/chat",
        json={"message": "a" * 4001}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "MESSAGE_TOO_LONG"


def test_invalid_history(client):
    response = client.post("/api/chat", json={
        "message": "Hello",
        "history": "invalid"
    })

    assert response.status_code == 400


def test_invalid_json(client):
    response = client.post(
        "/api/chat",
        data="not-json",
        content_type="application/json"
    )

    assert response.status_code == 400


def test_invalid_json_type(client):
    response = client.post("/api/chat", json=[])
    assert response.status_code == 400


def test_get_method_rejected(client):
    response = client.get("/api/chat")
    assert response.status_code == 405


def test_live_mode_unavailable():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "live",
        "ENABLE_MEMBER1_ENGINE": False,
    })

    response = app.test_client().post(
        "/api/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 503
