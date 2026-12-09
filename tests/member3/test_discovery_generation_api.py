import pytest

from app import create_app

from backend.services.discovery_preview import (
    get_discovery_preview,
)

from backend.database.connection import (
    initialize_database,
)

from backend.database.repository import add_message


def mock_discovery_engine(payload):
    result = get_discovery_preview()
    result["mode"] = "test"
    result["is_personalized"] = True
    return result


@pytest.fixture
def application(tmp_path):

    path = tmp_path / "test.db"

    initialize_database(path)

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "DATABASE_PATH": str(path),
        "APP_MODE": "live",
        "DISCOVERY_ENGINE_CALLABLE": mock_discovery_engine,
    })


@pytest.fixture
def client(application):
    return application.test_client()


def create_conversation(application, client, message=True):

    response = client.post(
        "/api/conversations",
        json={},
    )

    assert response.status_code == 201

    cid = response.get_json()["data"]["id"]

    if message:
        add_message(
            cid,
            "user",
            "I enjoy programming.",
            application.config["DATABASE_PATH"],
        )

    return cid


def generate(client, cid, payload=None):

    return client.post(
        f"/api/discoveries/{cid}/generate",
        json={} if payload is None else payload,
    )


def test_generate_success(application, client):

    cid = create_conversation(application, client)

    response = generate(client, cid)

    assert response.status_code == 201

    result = response.get_json()["data"]

    assert result["conversation_id"] == cid
    assert result["result"]["is_personalized"] is True


def test_saved_result(application, client):

    cid = create_conversation(application, client)

    generated = generate(client, cid)

    saved = client.get(
        f"/api/discoveries/{cid}"
    )

    assert saved.status_code == 200
    assert saved.get_json()["data"] == (
        generated.get_json()["data"]
    )


def test_mock_mode_disabled(application, client):

    cid = create_conversation(application, client)

    application.config["APP_MODE"] = "mock"

    assert generate(client, cid).status_code == 503


def test_missing_engine(application, client):

    cid = create_conversation(application, client)

    application.config["DISCOVERY_ENGINE_CALLABLE"] = None

    assert generate(client, cid).status_code == 503


def test_invalid_id(client):

    assert generate(client, "invalid").status_code == 400


def test_invalid_payload(application, client):

    cid = create_conversation(application, client)

    assert generate(
        client,
        cid,
        {"result": "invalid"},
    ).status_code == 400


def test_empty_conversation(application, client):

    cid = create_conversation(
        application,
        client,
        message=False,
    )

    assert generate(client, cid).status_code == 400


def test_unauthorized_owner(application, client):

    cid = create_conversation(application, client)

    other = application.test_client()

    assert generate(other, cid).status_code == 404


def test_duplicate_generation(application, client):

    cid = create_conversation(application, client)

    assert generate(client, cid).status_code == 201
    assert generate(client, cid).status_code == 409


def test_invalid_engine_result(application, client):

    cid = create_conversation(application, client)

    application.config["DISCOVERY_ENGINE_CALLABLE"] = (
        lambda payload: {}
    )

    assert generate(client, cid).status_code == 502

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_example_result_rejected(application, client):

    cid = create_conversation(application, client)

    application.config["DISCOVERY_ENGINE_CALLABLE"] = (
        lambda payload: get_discovery_preview()
    )

    assert generate(client, cid).status_code == 502


def test_engine_failure(application, client):

    cid = create_conversation(application, client)

    def failing_engine(payload):
        raise RuntimeError("private-api-key")

    application.config["DISCOVERY_ENGINE_CALLABLE"] = (
        failing_engine
    )

    response = generate(client, cid)

    assert response.status_code == 502
    assert "private-api-key" not in response.get_data(
        as_text=True
    )


def test_cross_site_request(application, client):

    cid = create_conversation(application, client)

    response = client.post(
        f"/api/discoveries/{cid}/generate",
        json={},
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 403
