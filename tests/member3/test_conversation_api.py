import pytest

from app import create_app

from backend.database.repository import add_message


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "api_test.db"),
    })


@pytest.fixture
def client(app):
    return app.test_client()


def create_test_conversation(client):
    response = client.post(
        "/api/conversations",
        json={}
    )

    assert response.status_code == 201

    return response.get_json()["data"]


def test_create_conversation(client):
    conversation = create_test_conversation(client)

    assert conversation["id"]
    assert conversation["title"] == "New conversation"


def test_create_custom_title(client):
    response = client.post(
        "/api/conversations",
        json={"title": "Career discovery"}
    )

    assert response.status_code == 201

    assert response.get_json()["data"]["title"] == "Career discovery"


def test_list_empty(client):
    response = client.get("/api/conversations")

    assert response.status_code == 200
    assert response.get_json()["data"] == []


def test_list_conversations(client):
    create_test_conversation(client)
    create_test_conversation(client)

    response = client.get("/api/conversations")

    assert response.status_code == 200
    assert len(response.get_json()["data"]) == 2


def test_get_conversation(client):
    conversation = create_test_conversation(client)
    cid = conversation["id"]

    response = client.get(f"/api/conversations/{cid}")

    assert response.status_code == 200
    assert response.get_json()["data"]["id"] == cid
    assert response.get_json()["data"]["messages"] == []


def test_get_conversation_with_messages(client, app):
    conversation = create_test_conversation(client)
    cid = conversation["id"]

    add_message(
        cid,
        "user",
        "Hello",
        app.config["DATABASE_PATH"]
    )

    response = client.get(f"/api/conversations/{cid}")

    messages = response.get_json()["data"]["messages"]

    assert len(messages) == 1
    assert messages[0]["content"] == "Hello"


def test_rename_conversation(client):
    conversation = create_test_conversation(client)
    cid = conversation["id"]

    response = client.patch(
        f"/api/conversations/{cid}",
        json={"title": "New title"}
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["title"] == "New title"


def test_delete_conversation(client):
    conversation = create_test_conversation(client)
    cid = conversation["id"]

    response = client.delete(f"/api/conversations/{cid}")

    assert response.status_code == 200
    assert response.get_json()["data"]["deleted"] is True

    response = client.get(f"/api/conversations/{cid}")

    assert response.status_code == 404


def test_missing_conversation(client):
    response = client.get("/api/conversations/missing")

    assert response.status_code == 404
    assert response.get_json()["success"] is False


def test_delete_missing_conversation(client):
    response = client.delete("/api/conversations/missing")

    assert response.status_code == 404


def test_rename_missing_conversation(client):
    response = client.patch(
        "/api/conversations/missing",
        json={"title": "New title"}
    )

    assert response.status_code == 404


@pytest.mark.parametrize("title", [
    "",
    " ",
    None,
    123,
    "a" * 101
])
def test_invalid_title(client, title):
    response = client.post(
        "/api/conversations",
        json={"title": title}
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_invalid_json(client):
    response = client.post(
        "/api/conversations",
        data="invalid",
        content_type="application/json"
    )

    assert response.status_code == 400


def test_invalid_rename(client):
    conversation = create_test_conversation(client)
    cid = conversation["id"]

    response = client.patch(
        f"/api/conversations/{cid}",
        json={"title": ""}
    )

    assert response.status_code == 400


def test_database_persistence(client, app):
    conversation = create_test_conversation(client)

    restarted_app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": app.config["DATABASE_PATH"]
    })

    with restarted_app.test_client() as new_client:

        # Simulate the same authorized browser after restart.
        cookie = client.get_cookie(
            app.config["SESSION_COOKIE_NAME"]
        )

        assert cookie is not None

        new_client.set_cookie(
            cookie.key,
            cookie.value
        )

        response = new_client.get(
            f"/api/conversations/{conversation['id']}"
        )

        assert response.status_code == 200
        assert response.get_json()["data"]["id"] == conversation["id"]


def test_conversation_api_does_not_break_chat(client):
    response = client.post(
        "/api/chat",
        json={"message": "Hello", "history": []}
    )

    assert response.status_code == 200
    assert response.get_json()["success"] is True
