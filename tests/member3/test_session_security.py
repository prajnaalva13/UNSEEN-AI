import pytest

from app import create_app

from backend.database.connection import (
    initialize_database,
    database_session,
)

from backend.database.repository import create_conversation


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "security-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "security.db"),
    })


def create_chat(client):
    response = client.post(
        "/api/conversations",
        json={}
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


def test_separate_sessions(app):
    first = app.test_client()
    second = app.test_client()

    create_chat(first)

    response = second.get("/api/conversations")

    assert response.get_json()["data"] == []


def test_owner_can_retrieve(app):
    client = app.test_client()
    cid = create_chat(client)

    assert client.get(
        f"/api/conversations/{cid}"
    ).status_code == 200


@pytest.mark.parametrize("method", [
    "GET", "PATCH", "DELETE"
])
def test_unauthorized_access_blocked(app, method):
    first = app.test_client()
    second = app.test_client()

    cid = create_chat(first)

    response = second.open(
        f"/api/conversations/{cid}",
        method=method,
        json={"title": "Unauthorized"}
    )

    assert response.status_code == 404

    assert first.get(
        f"/api/conversations/{cid}"
    ).status_code == 200


def test_unauthorized_chat_blocked(app):
    first = app.test_client()
    second = app.test_client()

    cid = create_chat(first)

    response = second.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": "Hello"
        }
    )

    assert response.status_code == 404

    conversation = first.get(
        f"/api/conversations/{cid}"
    ).get_json()["data"]

    assert conversation["messages"] == []


def test_owner_can_chat(app):
    client = app.test_client()
    cid = create_chat(client)

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": "Hello"
        }
    )

    assert response.status_code == 200


def test_cookie_protection(app):
    client = app.test_client()

    response = client.post(
        "/api/conversations",
        json={}
    )

    cookie = response.headers.get("Set-Cookie", "")

    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_owner_not_exposed(app):
    client = app.test_client()

    response = client.post(
        "/api/conversations",
        json={}
    )

    assert "owner_id" not in response.get_json()["data"]


def test_legacy_data_preserved_and_hidden(app):
    path = app.config["DATABASE_PATH"]

    initialize_database(path)

    legacy = create_conversation(path)

    client = app.test_client()

    assert client.get(
        f"/api/conversations/{legacy['id']}"
    ).status_code == 404

    with database_session(path) as db:
        row = db.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (legacy["id"],)
        ).fetchone()

        assert row is not None


def test_ownership_deleted_with_conversation(app):
    client = app.test_client()
    cid = create_chat(client)

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    with database_session(
        app.config["DATABASE_PATH"]
    ) as db:
        row = db.execute(
            """
            SELECT * FROM conversation_owners
            WHERE conversation_id = ?
            """,
            (cid,)
        ).fetchone()

        assert row is None


def test_session_survives_application_restart(app):
    first = app.test_client()
    cid = create_chat(first)

    restarted = create_app({
        "TESTING": True,
        "SECRET_KEY": app.config["SECRET_KEY"],
        "APP_MODE": "mock",
        "DATABASE_PATH": app.config["DATABASE_PATH"],
    })

    second = restarted.test_client()

    cookie = first.get_cookie(
        app.config["SESSION_COOKIE_NAME"]
    )

    second.set_cookie(
        cookie.key,
        cookie.value
    )

    assert second.get(
        f"/api/conversations/{cid}"
    ).status_code == 200
