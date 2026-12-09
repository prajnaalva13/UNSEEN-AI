"""Integrated privacy and security verification."""

import pytest

from app import create_app

from backend.database.connection import database_session


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "privacy-audit-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "privacy.db"),
    })


def create_chat(client, title="New conversation"):

    response = client.post(
        "/api/conversations",
        json={"title": title}
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


def send_message(client, cid, message):

    return client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": message,
            "history": []
        }
    )


def test_tampered_session_cannot_access_chat(app):

    owner = app.test_client()

    cid = create_chat(owner)

    cookie = owner.get_cookie(
        app.config["SESSION_COOKIE_NAME"]
    )

    assert cookie is not None

    value = cookie.value

    replacement = "A" if value[0] != "A" else "B"

    tampered = replacement + value[1:]

    attacker = app.test_client()

    attacker.set_cookie(cookie.key, tampered)

    response = attacker.get(
        f"/api/conversations/{cid}"
    )

    assert response.status_code == 404

    assert owner.get(
        f"/api/conversations/{cid}"
    ).status_code == 200


def test_private_history_isolated(app):

    first = app.test_client()
    second = app.test_client()

    first_id = create_chat(first)
    second_id = create_chat(second)

    assert send_message(
        first, first_id, "Private first conversation"
    ).status_code == 200

    assert send_message(
        second, second_id, "Private second conversation"
    ).status_code == 200

    first_records = first.get(
        "/api/conversations"
    ).get_json()["data"]

    second_records = second.get(
        "/api/conversations"
    ).get_json()["data"]

    assert {item["id"] for item in first_records} == {
        first_id
    }

    assert {item["id"] for item in second_records} == {
        second_id
    }

    assert first.get(
        f"/api/conversations/{second_id}"
    ).status_code == 404

    assert second.get(
        f"/api/conversations/{first_id}"
    ).status_code == 404


def test_malicious_text_stored_as_data(app):

    client = app.test_client()

    cid = create_chat(client)

    message = "<script>alert('test')</script>"

    assert send_message(
        client, cid, message
    ).status_code == 200

    record = client.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]

    assert record["messages"][0]["content"] == message


def test_sql_like_message_stored_safely(app):

    client = app.test_client()

    cid = create_chat(client)

    message = "Test'; DROP TABLE messages; --"

    assert send_message(
        client, cid, message
    ).status_code == 200

    record = client.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]

    assert record["messages"][0]["content"] == message

    assert len(record["messages"]) == 2


def test_conversation_deletion_removes_messages(app):

    client = app.test_client()

    cid = create_chat(client)

    assert send_message(
        client, cid, "Delete this conversation"
    ).status_code == 200

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    assert client.get(
        f"/api/conversations/{cid}"
    ).status_code == 404

    with database_session(
        app.config["DATABASE_PATH"]
    ) as db:

        for table, column in [
            ("conversations", "id"),
            ("messages", "conversation_id"),
            ("conversation_owners", "conversation_id"),
        ]:

            count = db.execute(
                f"SELECT COUNT(*) FROM {table} WHERE {column} = ?",
                (cid,)
            ).fetchone()[0]

            assert count == 0


def test_deleted_conversation_cannot_receive_messages(app):

    client = app.test_client()

    cid = create_chat(client)

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    assert send_message(
        client, cid, "Hello again"
    ).status_code == 404


def test_database_integrity(app):

    client = app.test_client()

    cid = create_chat(client)

    assert send_message(
        client, cid, "Hello"
    ).status_code == 200

    with database_session(
        app.config["DATABASE_PATH"]
    ) as db:

        assert db.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert db.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []


@pytest.mark.parametrize("path", [
    "/.env",
    "/.git/config",
    "/instance/unseen_ai.db",
    "/backend/config.py",
    "/static/../.env",
])
def test_sensitive_files_not_public(app, path):

    response = app.test_client().get(path)

    assert response.status_code in (403, 404)


def test_security_layers_work_together(app):

    client = app.test_client()

    cid = create_chat(client)

    response = send_message(
        client, cid, "Hello"
    )

    assert response.status_code == 200

    assert "no-store" in response.headers["Cache-Control"]

    assert response.headers["X-Frame-Options"] == "DENY"

    assert "Content-Security-Policy" in response.headers

    assert response.get_json()["success"] is True


def test_cross_site_chat_does_not_save_messages(app):

    client = app.test_client()

    cid = create_chat(client)

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": "Unauthorized request"
        },
        headers={
            "Origin": "https://foreign.example"
        }
    )

    assert response.status_code == 403

    record = client.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]

    assert record["messages"] == []
