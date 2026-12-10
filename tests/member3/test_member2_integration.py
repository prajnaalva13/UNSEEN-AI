import pytest

from app import create_app
from backend.integration.member1_adapter import (
    create_conversation_adapter,
)


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "temporary-member2-test-key",
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "APP_MODE": "live",
        "ENABLE_MEMBER1_ENGINE": False,
        "CONVERSATION_ENGINE_CALLABLE":
            create_conversation_adapter(mode="mock"),
        "DISCOVERY_ENGINE_CALLABLE": None,
    })


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def conversation_id(client):
    response = client.post(
        "/api/conversations",
        json={"title": "Member 2 integration test"},
    )
    assert response.status_code == 201

    data = response.get_json()["data"]
    conversation = data.get("conversation", data)
    cid = conversation.get("id") or conversation.get("conversation_id")

    assert cid
    return cid


def send_message(client, cid, message):
    response = client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": message,
            "history": [],
        },
    )
    assert response.status_code == 200, response.get_json()


def share_interests(client, cid):
    for message in [
        "I enjoy coding and drawing.",
        "I like design, psychology and helping people.",
        "I want to build creative technology projects.",
    ]:
        send_message(client, cid, message)


@pytest.fixture
def saved_discovery(client, conversation_id):
    share_interests(client, conversation_id)

    url = f"/api/discoveries/{conversation_id}"

    response = client.post(url + "/generate", json={})
    assert response.status_code == 201, response.get_json()

    response = client.get(url)
    assert response.status_code == 200

    return url, response.get_json()["data"]


def test_member2_registered(app):
    assert callable(app.config["DISCOVERY_ENGINE_CALLABLE"])


def test_processing_mode_is_local(app):
    assert app.config["DISCOVERY_PROCESSING_MODE"] == "local"


def test_dashboard_processing_disclosure(client):
    response = client.get("/discoveries")
    assert response.status_code == 200
    assert b'id="discovery-processing-mode" hidden>local' in response.data
    assert b"does not send your conversation" in response.data


def test_unknown_engine_not_marked_local(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "temporary-custom-engine-test",
        "DATABASE_PATH": str(tmp_path / "custom.db"),
        "APP_MODE": "live",
        "ENABLE_MEMBER1_ENGINE": False,
        "DISCOVERY_ENGINE_CALLABLE": lambda payload: {},
    })

    assert app.config["DISCOVERY_PROCESSING_MODE"] == "unknown"


def test_personalized_discovery(saved_discovery):
    _, snapshot = saved_discovery
    result = snapshot["result"]

    assert result["is_personalized"] is True
    assert result["mode"] == "member2_knowledge_matching"


@pytest.mark.parametrize("field", [
    "hidden_strengths",
    "interests",
    "opportunities",
    "unexpected_connections",
    "action_roadmap",
])
def test_discovery_collections(saved_discovery, field):
    _, snapshot = saved_discovery
    assert snapshot["result"][field]


def test_insufficient_evidence(client, conversation_id):
    send_message(client, conversation_id, "Hi")

    url = f"/api/discoveries/{conversation_id}"
    response = client.post(url + "/generate", json={})

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == (
        "INSUFFICIENT_DISCOVERY_INPUT"
    )


def test_empty_report_not_saved(client, conversation_id):
    send_message(client, conversation_id, "Hello")

    url = f"/api/discoveries/{conversation_id}"

    assert client.post(url + "/generate", json={}).status_code == 400
    assert client.get(url).status_code == 404


def test_retry_after_insufficient_evidence(client, conversation_id):
    send_message(client, conversation_id, "Hi")

    url = f"/api/discoveries/{conversation_id}"

    assert client.post(url + "/generate", json={}).status_code == 400

    share_interests(client, conversation_id)

    assert client.post(url + "/generate", json={}).status_code == 201
    assert client.get(url).status_code == 200


def test_duplicate_generation(client, saved_discovery):
    url, _ = saved_discovery
    assert client.post(url + "/generate", json={}).status_code == 409


def test_discovery_ownership(app, saved_discovery):
    url, _ = saved_discovery
    outsider = app.test_client()

    assert outsider.get(url).status_code == 404
    assert outsider.post(url + "/generate", json={}).status_code == 404


def test_roadmap_progress(client, saved_discovery):
    url, snapshot = saved_discovery
    stage = snapshot["result"]["action_roadmap"][0]

    response = client.patch(
        url + "/progress",
        json={
            "revision": snapshot["revision"],
            "stage_id": stage["id"],
            "task_index": 0,
            "completed": True,
        },
    )

    assert response.status_code == 200

    saved = client.get(url).get_json()["data"]

    assert any(
        item["stage_id"] == stage["id"]
        and item["task_index"] == 0
        for item in saved["completed_tasks"]
    )


def test_roadmap_reset(client, saved_discovery):
    url, snapshot = saved_discovery
    stage = snapshot["result"]["action_roadmap"][0]

    response = client.patch(
        url + "/progress",
        json={
            "revision": snapshot["revision"],
            "stage_id": stage["id"],
            "task_index": 0,
            "completed": True,
        },
    )

    assert response.status_code == 200

    response = client.post(
        url + "/progress/reset",
        json={"revision": snapshot["revision"]},
    )

    assert response.status_code == 200

    saved = client.get(url).get_json()["data"]
    assert saved["completed_tasks"] == []
