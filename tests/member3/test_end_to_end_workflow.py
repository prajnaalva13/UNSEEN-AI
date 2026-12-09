"""Complete UNSEEN AI backend workflow integration tests."""

import sqlite3
from uuid import uuid4

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "end-to-end-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "workflow.db"),
    })


@pytest.fixture
def client(app):

    return app.test_client()


def create_conversation(client, title=None):

    payload = {}

    if title is not None:
        payload["title"] = title

    response = client.post(
        "/api/conversations",
        json=payload,
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


def send_message(client, cid, message):

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": message,
            "history": [],
        },
    )

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert data["conversation_id"] == cid
    assert data["persistent"] is True
    assert isinstance(data["reply"], str)
    assert data["reply"].strip()

    return data


def save_discovery(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 201

    return response.get_json()["data"]


def get_discovery(client, cid):

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert response.status_code == 200

    return response.get_json()["data"]


def complete_task(
    client,
    snapshot,
    stage_index=0,
    task_index=0,
    completed=True,
):

    cid = snapshot["conversation_id"]

    stage = snapshot["result"]["action_roadmap"][
        stage_index
    ]

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json={
            "revision": snapshot["revision"],
            "stage_id": stage["id"],
            "task_index": task_index,
            "completed": completed,
        },
    )

    assert response.status_code == 200

    return response.get_json()["data"]


def transfer_session(app, source, destination):

    name = app.config["SESSION_COOKIE_NAME"]

    cookie = source.get_cookie(name)

    assert cookie is not None

    destination.set_cookie(
        cookie.key,
        cookie.value,
    )


def test_complete_user_journey(client):

    assert client.get("/").status_code == 200

    assert client.get("/chat").status_code == 200

    cid = create_conversation(client)

    for message in (
        "Hello",
        "I enjoy programming",
        "I like solving problems",
        "I want to explore career opportunities",
    ):

        send_message(client, cid, message)

    detail = client.get(
        f"/api/conversations/{cid}"
    )

    assert detail.status_code == 200

    page = client.get(
        f"/discoveries?conversation_id={cid}"
    )

    assert page.status_code == 200

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404

    snapshot = save_discovery(client, cid)

    assert snapshot["result"]["is_personalized"] is False

    snapshot = complete_task(client, snapshot)

    assert len(snapshot["completed_tasks"]) == 1

    reloaded = get_discovery(client, cid)

    assert reloaded == snapshot


def test_multiple_chat_messages_are_saved(app, client):

    cid = create_conversation(client)

    messages = [
        "Hello",
        "I enjoy technology",
        "I want to learn something new",
    ]

    for message in messages:

        send_message(client, cid, message)

    with sqlite3.connect(
        app.config["DATABASE_PATH"]
    ) as connection:

        rows = connection.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (cid,),
        ).fetchall()

    assert len(rows) == 6

    assert [
        row[1] for row in rows
        if row[0] == "user"
    ] == messages

    assert [
        row[0] for row in rows
    ] == ["user", "assistant"] * 3


def test_uncertain_user_receives_guidance(client):

    cid = create_conversation(client)

    first = send_message(
        client,
        cid,
        "I don't know",
    )

    second = send_message(
        client,
        cid,
        "Not sure",
    )

    assert first["reply"] != second["reply"]

    assert "?" in first["reply"]

    assert "?" in second["reply"]


def test_conversation_and_discovery_link(client):

    cid = create_conversation(client)

    send_message(client, cid, "Hello")

    snapshot = save_discovery(client, cid)

    assert snapshot["conversation_id"] == cid

    assert get_discovery(
        client, cid
    )["conversation_id"] == cid


def test_all_discovery_sections_available(client):

    cid = create_conversation(client)

    result = save_discovery(
        client, cid
    )["result"]

    for key in (
        "hidden_strengths",
        "interests",
        "opportunities",
        "unexpected_connections",
        "action_roadmap",
    ):

        assert isinstance(result[key], list)

        assert result[key]


def test_opportunity_explanations_available(client):

    cid = create_conversation(client)

    opportunities = save_discovery(
        client, cid
    )["result"]["opportunities"]

    for opportunity in opportunities:

        assert opportunity["title"].strip()

        assert opportunity["reason"].strip()

        assert opportunity["action_steps"]


def test_unexpected_connections_available(client):

    cid = create_conversation(client)

    connections = save_discovery(
        client, cid
    )["result"]["unexpected_connections"]

    for connection in connections:

        assert len(connection["interests"]) >= 2

        assert connection["title"].strip()

        assert connection["reason"].strip()


def test_progress_across_multiple_stages(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    for stage_index in (0, 1, 2):

        snapshot = complete_task(
            client,
            snapshot,
            stage_index=stage_index,
        )

    assert len(snapshot["completed_tasks"]) == 3

    assert len({
        task["stage_id"]
        for task in snapshot["completed_tasks"]
    }) == 3


def test_full_roadmap_completion(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    stages = snapshot["result"]["action_roadmap"]

    total = sum(
        len(stage["tasks"])
        for stage in stages
    )

    for stage_index, stage in enumerate(stages):

        for task_index in range(len(stage["tasks"])):

            snapshot = complete_task(
                client,
                snapshot,
                stage_index=stage_index,
                task_index=task_index,
            )

    assert total > 0

    assert len(snapshot["completed_tasks"]) == total


def test_uncomplete_and_reload(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    snapshot = complete_task(client, snapshot)

    snapshot = complete_task(
        client,
        snapshot,
        completed=False,
    )

    assert snapshot["completed_tasks"] == []

    assert get_discovery(
        client, cid
    )["completed_tasks"] == []


def test_reset_preserves_chat_and_discovery(app, client):

    cid = create_conversation(client)

    send_message(client, cid, "Hello")

    snapshot = save_discovery(client, cid)

    snapshot = complete_task(client, snapshot)

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": snapshot["revision"]},
    )

    assert response.status_code == 200

    result = response.get_json()["data"]

    assert result["completed_tasks"] == []

    assert result["result"] == snapshot["result"]

    with sqlite3.connect(
        app.config["DATABASE_PATH"]
    ) as connection:

        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM messages
            WHERE conversation_id = ?
            """,
            (cid,),
        ).fetchone()[0]

    assert count == 2


def test_complete_workflow_survives_restart(app, client):

    cid = create_conversation(client)

    send_message(client, cid, "Hello")

    snapshot = save_discovery(client, cid)

    snapshot = complete_task(client, snapshot)

    restarted = create_app({
        "TESTING": True,
        "SECRET_KEY": app.config["SECRET_KEY"],
        "APP_MODE": "mock",
        "DATABASE_PATH": app.config["DATABASE_PATH"],
    })

    restored_client = restarted.test_client()

    transfer_session(
        app,
        client,
        restored_client,
    )

    assert restored_client.get(
        f"/api/conversations/{cid}"
    ).status_code == 200

    assert get_discovery(
        restored_client, cid
    ) == snapshot


def test_restart_without_session_denies_access(app, client):

    cid = create_conversation(client)

    save_discovery(client, cid)

    restarted = create_app({
        "TESTING": True,
        "SECRET_KEY": app.config["SECRET_KEY"],
        "APP_MODE": "mock",
        "DATABASE_PATH": app.config["DATABASE_PATH"],
    })

    outsider = restarted.test_client()

    assert outsider.get(
        f"/api/conversations/{cid}"
    ).status_code == 404

    assert outsider.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_two_conversations_remain_independent(client):

    first = create_conversation(client, "First")

    second = create_conversation(client, "Second")

    send_message(client, first, "I enjoy technology")

    send_message(client, second, "I enjoy art")

    first_snapshot = save_discovery(client, first)

    second_snapshot = save_discovery(client, second)

    complete_task(client, first_snapshot)

    assert len(
        get_discovery(client, first)["completed_tasks"]
    ) == 1

    assert get_discovery(
        client, second
    ) == second_snapshot


def test_two_users_remain_independent(app, client):

    outsider = app.test_client()

    first = create_conversation(client)

    second = create_conversation(outsider)

    send_message(client, first, "Hello")

    send_message(outsider, second, "Hello")

    first_snapshot = save_discovery(client, first)

    second_snapshot = save_discovery(outsider, second)

    complete_task(client, first_snapshot)

    assert outsider.get(
        f"/api/discoveries/{first}"
    ).status_code == 404

    assert client.get(
        f"/api/discoveries/{second}"
    ).status_code == 404

    assert get_discovery(
        outsider, second
    ) == second_snapshot


def test_unauthorized_chat_write_denied(app, client):

    cid = create_conversation(client)

    outsider = app.test_client()

    response = outsider.post(
        "/api/chat",
        json={
            "conversation_id": cid,
            "message": "Unauthorized message",
            "history": [],
        },
    )

    assert response.status_code == 404


def test_unauthorized_discovery_creation_denied(app, client):

    cid = create_conversation(client)

    outsider = app.test_client()

    response = outsider.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 404

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_invalid_revision_preserves_progress(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    snapshot = complete_task(client, snapshot)

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json={
            "revision": str(uuid4()),
            "stage_id": snapshot["result"][
                "action_roadmap"
            ][0]["id"],
            "task_index": 0,
            "completed": False,
        },
    )

    assert response.status_code == 409

    assert get_discovery(client, cid) == snapshot


def test_invalid_task_preserves_progress(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    snapshot = complete_task(client, snapshot)

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json={
            "revision": snapshot["revision"],
            "stage_id": snapshot["result"][
                "action_roadmap"
            ][0]["id"],
            "task_index": 99999,
            "completed": True,
        },
    )

    assert response.status_code == 400

    assert get_discovery(client, cid) == snapshot


def test_cross_site_progress_write_denied(client):

    cid = create_conversation(client)

    snapshot = save_discovery(client, cid)

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        headers={
            "Origin": "https://untrusted.example",
            "Sec-Fetch-Site": "cross-site",
        },
        json={
            "revision": snapshot["revision"],
            "stage_id": snapshot["result"][
                "action_roadmap"
            ][0]["id"],
            "task_index": 0,
            "completed": True,
        },
    )

    assert response.status_code == 403

    assert get_discovery(
        client, cid
    )["completed_tasks"] == []


def test_private_discovery_response_headers(client):

    cid = create_conversation(client)

    save_discovery(client, cid)

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert response.status_code == 200

    assert "no-store" in response.headers[
        "Cache-Control"
    ]

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert "Content-Security-Policy" in response.headers


def test_delete_complete_conversation_workflow(app, client):

    cid = create_conversation(client)

    send_message(client, cid, "Hello")

    snapshot = save_discovery(client, cid)

    complete_task(client, snapshot)

    response = client.delete(
        f"/api/conversations/{cid}"
    )

    assert response.status_code == 200

    assert client.get(
        f"/api/conversations/{cid}"
    ).status_code == 404

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404

    with sqlite3.connect(
        app.config["DATABASE_PATH"]
    ) as connection:

        for table in (
            "messages",
            "conversation_owners",
            "discovery_results",
            "roadmap_progress",
        ):

            count = connection.execute(
                f"""
                SELECT COUNT(*)
                FROM {table}
                WHERE conversation_id = ?
                """,
                (cid,),
            ).fetchone()[0]

            assert count == 0

        assert connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []


def test_deleting_one_conversation_preserves_another(client):

    first = create_conversation(client)

    second = create_conversation(client)

    save_discovery(client, first)

    second_snapshot = save_discovery(client, second)

    second_snapshot = complete_task(
        client,
        second_snapshot,
    )

    assert client.delete(
        f"/api/conversations/{first}"
    ).status_code == 200

    assert get_discovery(
        client, second
    ) == second_snapshot


def test_database_integrity_after_complete_workflow(app, client):

    cid = create_conversation(client)

    send_message(client, cid, "Hello")

    snapshot = save_discovery(client, cid)

    complete_task(client, snapshot)

    with sqlite3.connect(
        app.config["DATABASE_PATH"]
    ) as connection:

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []

        tables = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }

        assert {
            "conversations",
            "messages",
            "conversation_owners",
            "discovery_results",
            "roadmap_progress",
        }.issubset(tables)
