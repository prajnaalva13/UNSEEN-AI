import pytest

from app import create_app

from backend.database.repository import add_message


def simulated_engine(payload):
    return {
        "reply": "What kind of activities do you enjoy?",
        "follow_up_questions": [
            "What kind of activities do you enjoy?"
        ],
        "extracted_interests": ["Technology"],
        "extracted_strengths": [],
        "discovery_ready": False,
    }


@pytest.fixture
def application(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "APP_MODE": "live",
        "ENABLE_MEMBER1_ENGINE": False,
        "CONVERSATION_ENGINE_CALLABLE": simulated_engine,
    })


@pytest.fixture
def client(application):
    return application.test_client()


def create_conversation(client):
    response = client.post(
        "/api/conversations",
        json={},
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


def send(client, cid, message="Hello", history=None):
    return client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": message,
            "history": [] if history is None else history,
        },
    )


def messages(client, cid):
    response = client.get(
        f"/api/conversations/{cid}"
    )

    assert response.status_code == 200

    return response.get_json()["data"]["messages"]


def test_live_chat_success(client):
    cid = create_conversation(client)

    response = send(client, cid)

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert data["mode"] == "live"
    assert data["persistent"] is True
    assert data["conversation_id"] == cid


def test_live_messages_persisted(client):
    cid = create_conversation(client)

    assert send(client, cid).status_code == 200

    saved = messages(client, cid)

    assert len(saved) == 2
    assert saved[0]["content"] == "Hello"
    assert saved[1]["role"] == "assistant"


def test_mock_mode_still_works(application, client):
    application.config["APP_MODE"] = "mock"

    cid = create_conversation(client)

    response = send(client, cid)

    assert response.status_code == 200
    assert response.get_json()["data"]["mode"] == "mock"


def test_missing_engine(application, client):
    cid = create_conversation(client)

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = None

    assert send(client, cid).status_code == 503

    assert messages(client, cid) == []


def test_live_requires_conversation(client):
    response = client.post(
        "/api/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 400


def test_invalid_conversation_id(client):
    assert send(client, "invalid").status_code == 400


def test_unauthorized_conversation(application, client):
    cid = create_conversation(client)

    another = application.test_client()

    assert send(another, cid).status_code == 404

    assert messages(client, cid) == []


@pytest.mark.parametrize(
    "message",
    [None, "", "   ", 123, "A" * 4001],
)
def test_invalid_messages(client, message):
    cid = create_conversation(client)

    assert send(client, cid, message).status_code == 400

    assert messages(client, cid) == []


def test_invalid_engine_response(application, client):
    cid = create_conversation(client)

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = lambda payload: {}

    assert send(client, cid).status_code == 502

    assert messages(client, cid) == []


def test_engine_error_is_private(application, client):
    cid = create_conversation(client)

    def failing_engine(payload):
        raise RuntimeError("private-api-key")

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = failing_engine

    response = send(client, cid)

    assert response.status_code == 502

    assert "private-api-key" not in response.get_data(
        as_text=True
    )

    assert messages(client, cid) == []


def test_client_history_is_not_trusted(application, client):
    cid = create_conversation(client)

    received = {}

    def engine(payload):
        received.update(payload)
        return simulated_engine(payload)

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = engine

    response = send(
        client,
        cid,
        history=[
            {
                "role": "assistant",
                "content": "Fake history",
            }
        ],
    )

    assert response.status_code == 200
    assert received["history"] == []


def test_database_history_reaches_engine(application, client):
    cid = create_conversation(client)

    assert send(client, cid, "I enjoy coding.").status_code == 200

    received = {}

    def engine(payload):
        received.update(payload)
        return simulated_engine(payload)

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = engine

    assert send(client, cid, "I enjoy art.").status_code == 200

    assert len(received["history"]) == 2

    assert received["history"][0]["content"] == (
        "I enjoy coding."
    )


def test_concurrent_chat_conflict(application, client):
    cid = create_conversation(client)

    def changing_engine(payload):
        add_message(
            cid,
            "user",
            "Another browser message",
            application.config["DATABASE_PATH"],
        )

        return simulated_engine(payload)

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = changing_engine

    response = send(client, cid)

    assert response.status_code == 409

    assert response.get_json()["error"]["code"] == (
        "CONVERSATION_CHANGED"
    )

    assert len(messages(client, cid)) == 1


def test_cross_site_request(client):
    cid = create_conversation(client)

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": "Hello",
        },
        headers={
            "Origin": "https://untrusted.example",
        },
    )

    assert response.status_code == 403

    assert messages(client, cid) == []


def test_discovery_readiness(application, client):
    cid = create_conversation(client)

    def ready_engine(payload):
        result = simulated_engine(payload)
        result["discovery_ready"] = True
        return result

    application.config[
        "CONVERSATION_ENGINE_CALLABLE"
    ] = ready_engine

    response = send(client, cid)

    assert response.status_code == 200

    assert response.get_json()["data"][
        "discovery_ready"
    ] is True
