import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "chat_test.db"),
    })


@pytest.fixture
def client(app):
    return app.test_client()


def create_chat(client):
    response = client.post(
        "/api/conversations",
        json={}
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


def send(client, cid, message):
    return client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": message,
        }
    )


def retrieve(client, cid):
    return client.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]


def test_persistent_chat(client):
    cid = create_chat(client)

    response = send(client, cid, "Hello")

    assert response.status_code == 200
    assert response.get_json()["data"]["persistent"] is True

    messages = retrieve(client, cid)["messages"]

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_multiple_messages(client):
    cid = create_chat(client)

    send(client, cid, "Hello")
    send(client, cid, "I enjoy coding")

    assert len(retrieve(client, cid)["messages"]) == 4


def test_automatic_title(client):
    cid = create_chat(client)

    send(client, cid, "Explore technology")

    assert retrieve(client, cid)["title"] == "Explore technology"


def test_missing_conversation(client):
    from uuid import uuid4

    response = send(client, str(uuid4()), "Hello")

    assert response.status_code == 404


def test_invalid_conversation_id(client):
    response = send(client, 123, "Hello")

    assert response.status_code == 400


def test_invalid_message_not_saved(client):
    cid = create_chat(client)

    response = send(client, cid, "")

    assert response.status_code == 400
    assert retrieve(client, cid)["messages"] == []


def test_uncertain_answer_gets_guidance(client):
    cid = create_chat(client)

    response = send(client, cid, "I don't know")

    reply = response.get_json()["data"]["reply"]

    assert "That's okay" in reply
    assert "creating things" in reply.lower()


def test_uncertain_questions_not_repeated(client):
    cid = create_chat(client)

    first = send(client, cid, "I don't know")
    second = send(client, cid, "Not sure")

    assert (
        first.get_json()["data"]["reply"]
        != second.get_json()["data"]["reply"]
    )


def test_greeting_has_examples(client):
    cid = create_chat(client)

    response = send(client, cid, "Hello")

    reply = response.get_json()["data"]["reply"]

    assert "free time" in reply
    assert "For example" in reply


def test_strength_question_is_concrete(client):
    cid = create_chat(client)

    response = send(
        client,
        cid,
        "Discover my hidden strengths"
    )

    reply = response.get_json()["data"]["reply"]

    assert "friends or family" in reply


def test_history_survives_restart(client, app):
    cid = create_chat(client)

    send(client, cid, "Hello")

    restarted = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": app.config["DATABASE_PATH"],
    })

    with restarted.test_client() as new_client:

        # Simulate the same authorized browser after restart.
        cookie = client.get_cookie(
            app.config["SESSION_COOKIE_NAME"]
        )

        assert cookie is not None

        new_client.set_cookie(
            cookie.key,
            cookie.value
        )

        conversation = retrieve(new_client, cid)

        assert len(conversation["messages"]) == 2


def test_conversations_remain_separate(client):
    first = create_chat(client)
    second = create_chat(client)

    send(client, first, "Hello")

    assert len(retrieve(client, first)["messages"]) == 2
    assert retrieve(client, second)["messages"] == []


def test_legacy_chat_compatible(client):
    response = client.post(
        "/api/chat",
        json={
            "message": "Hello",
            "history": [],
        }
    )

    assert response.status_code == 200
    assert response.get_json()["success"] is True


def test_delete_persistent_conversation(client):
    cid = create_chat(client)

    send(client, cid, "Hello")

    response = client.delete(
        f"/api/conversations/{cid}"
    )

    assert response.status_code == 200

    assert client.get(
        f"/api/conversations/{cid}"
    ).status_code == 404
