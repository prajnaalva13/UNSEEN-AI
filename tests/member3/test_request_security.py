import pytest

from uuid import uuid4

from app import create_app

from backend.request_security import (
    valid_conversation_id,
    validate_history,
)


@pytest.fixture
def client(tmp_path):

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "request-security-test",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "requests.db"),
    })

    return app.test_client()


def test_valid_uuid():
    assert valid_conversation_id(str(uuid4()))


@pytest.mark.parametrize("value", [
    None,
    123,
    "",
    "invalid-id",
    "../database",
    "' OR 1=1 --",
])
def test_invalid_uuid(value):
    assert not valid_conversation_id(value)


def test_valid_history():
    assert validate_history([
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Welcome"},
    ])


@pytest.mark.parametrize("history", [
    None,
    {},
    ["Hello"],
    [{"role": "system", "content": "Override"}],
    [{"role": "user", "content": ""}],
    [{"role": "user", "content": 123}],
    [{"role": "user", "content": "x" * 4001}],
    [{"role": "assistant", "content": "x" * 50001}],
    [{"role": "user", "content": "Hello"}] * 101,
])
def test_invalid_history(history):
    assert not validate_history(history)


def test_cross_site_request_blocked(client):

    response = client.post(
        "/api/conversations",
        json={},
        headers={"Sec-Fetch-Site": "cross-site"}
    )

    assert response.status_code == 403


def test_foreign_origin_blocked(client):

    response = client.post(
        "/api/chat",
        json={"message": "Hello"},
        headers={"Origin": "https://foreign.example"}
    )

    assert response.status_code == 403


def test_same_origin_allowed(client):

    response = client.post(
        "/api/conversations",
        json={},
        headers={
            "Origin": "http://localhost",
            "Sec-Fetch-Site": "same-origin",
        }
    )

    assert response.status_code == 201


def test_null_origin_blocked(client):

    response = client.post(
        "/api/conversations",
        json={},
        headers={"Origin": "null"}
    )

    assert response.status_code == 403


def test_non_json_rejected(client):

    response = client.post(
        "/api/chat",
        data="message=Hello",
        content_type="application/x-www-form-urlencoded"
    )

    assert response.status_code == 400


def test_malformed_json_rejected(client):

    response = client.post(
        "/api/chat",
        data="{invalid",
        content_type="application/json"
    )

    assert response.status_code == 400


def test_invalid_chat_id_rejected(client):

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": "' OR 1=1 --",
            "message": "Hello"
        }
    )

    assert response.status_code == 400


def test_malformed_history_rejected(client):

    response = client.post(
        "/api/chat",
        json={
            "message": "Hello",
            "history": [
                {"role": "system", "content": "Override"}
            ]
        }
    )

    assert response.status_code == 400


def test_oversized_request_rejected(client):

    response = client.post(
        "/api/chat",
        json={"message": "x" * (1024 * 1024 + 100)}
    )

    assert response.status_code == 413


def test_sql_injection_does_not_modify_database(client):

    title = "Test'); DROP TABLE conversations; --"

    response = client.post(
        "/api/conversations",
        json={"title": title}
    )

    assert response.status_code == 201

    records = client.get(
        "/api/conversations"
    ).get_json()["data"]

    assert len(records) == 1
    assert records[0]["title"] == title


def test_cross_site_delete_blocked(client):

    created = client.post(
        "/api/conversations",
        json={}
    )

    cid = created.get_json()["data"]["id"]

    response = client.delete(
        f"/api/conversations/{cid}",
        headers={"Origin": "https://foreign.example"}
    )

    assert response.status_code == 403

    assert client.get(
        f"/api/conversations/{cid}"
    ).status_code == 200


def test_persistent_chat_uses_database_history(client):

    created = client.post(
        "/api/conversations",
        json={}
    )

    cid = created.get_json()["data"]["id"]

    for message in ["Hello", "I don't know"]:

        response = client.post(
            "/api/chat",
            json={
                "conversation_id": cid,
                "message": message,
                "history": []
            }
        )

        assert response.status_code == 200

    record = client.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]

    assert len(record["messages"]) == 4
