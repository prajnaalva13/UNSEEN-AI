"""Persistent roadmap frontend and API integration tests."""

from pathlib import Path

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "roadmap-integration-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "roadmap.db"),
    })


@pytest.fixture
def client(app):

    return app.test_client()


@pytest.fixture
def saved(client):

    cid = client.post(
        "/api/conversations",
        json={},
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 201

    return response.get_json()["data"]


def payload(saved, index=0, completed=True):

    return {
        "revision": saved["revision"],
        "stage_id": saved["result"]["action_roadmap"][0]["id"],
        "task_index": index,
        "completed": completed,
    }


def test_roadmap_controller_connected(client):

    response = client.get("/discoveries")

    assert response.status_code == 200

    assert b"persistentRoadmap.js" in response.data


def test_roadmap_controller_asset(client):

    assert client.get(
        "/static/js/persistentRoadmap.js"
    ).status_code == 200


def test_roadmap_script_order(client):

    page = client.get("/discoveries").data

    for filename in (
        b"roadmap.js",
        b"discoveryAPI.js",
        b"persistentDiscoveries.js",
    ):

        assert (
            page.index(filename)
            < page.index(b"persistentRoadmap.js")
        )


def test_accessible_roadmap_save_status(client):

    page = client.get("/discoveries").data

    assert b'id="roadmap-save-status"' in page

    assert b'aria-live="polite"' in page


def test_roadmap_task_identifiers():

    source = Path(
        "static/js/roadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert "dataset.stageId" in source

    assert "dataset.taskIndex" in source


def test_temporary_handlers_guarded():

    source = Path(
        "static/js/roadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert source.count(
        "if (window.UnseenPersistentRoadmap) return;"
    ) >= 2


def test_complete_task(client, saved):

    cid = saved["conversation_id"]

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved),
    )

    assert response.status_code == 200

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 1


def test_progress_survives_reload(client, saved):

    cid = saved["conversation_id"]

    client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved),
    )

    client.get("/discoveries")

    result = client.get(
        f"/api/discoveries/{cid}"
    ).get_json()["data"]

    assert len(result["completed_tasks"]) == 1


def test_uncomplete_task(client, saved):

    cid = saved["conversation_id"]

    client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved),
    )

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved, completed=False),
    )

    assert response.status_code == 200

    assert response.get_json()["data"]["completed_tasks"] == []


def test_multiple_completed_tasks(client, saved):

    cid = saved["conversation_id"]

    for index in (0, 1):

        response = client.patch(
            f"/api/discoveries/{cid}/progress",
            json=payload(saved, index=index),
        )

        assert response.status_code == 200

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 2


def test_reset_saved_progress(client, saved):

    cid = saved["conversation_id"]

    client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved),
    )

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
    )

    assert response.status_code == 200

    assert response.get_json()["data"]["completed_tasks"] == []


def test_reset_preserves_discoveries(client, saved):

    cid = saved["conversation_id"]

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
    )

    assert response.status_code == 200

    assert (
        response.get_json()["data"]["result"]
        == saved["result"]
    )


def test_progress_is_private(app, client, saved):

    cid = saved["conversation_id"]

    outsider = app.test_client()

    response = outsider.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload(saved),
    )

    assert response.status_code == 404


def test_reset_is_private(app, client, saved):

    cid = saved["conversation_id"]

    outsider = app.test_client()

    response = outsider.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
    )

    assert response.status_code == 404


def test_duplicate_completion_is_idempotent(client, saved):

    cid = saved["conversation_id"]

    for _ in range(3):

        response = client.patch(
            f"/api/discoveries/{cid}/progress",
            json=payload(saved),
        )

        assert response.status_code == 200

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 1


def test_progress_is_conversation_specific(client, saved):

    first = saved["conversation_id"]

    second = client.post(
        "/api/conversations",
        json={},
    ).get_json()["data"]["id"]

    client.post(
        f"/api/discoveries/{second}/preview",
        json={},
    )

    client.patch(
        f"/api/discoveries/{first}/progress",
        json=payload(saved),
    )

    result = client.get(
        f"/api/discoveries/{second}"
    ).get_json()["data"]

    assert result["completed_tasks"] == []


def test_controller_uses_saved_progress():

    source = Path(
        "static/js/persistentRoadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert "snapshot.completed_tasks" in source

    assert "snapshot.revision" in source


def test_controller_prevents_stale_updates():

    source = Path(
        "static/js/persistentRoadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert "token === generation" in source

    assert "getSelectedId()" in source


def test_controller_recovers_after_failure():

    source = Path(
        "static/js/persistentRoadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert "recoverProgress" in source

    assert "UnseenDiscoveryAPI.get(id)" in source


def test_reset_requires_confirmation():

    source = Path(
        "static/js/persistentRoadmap.js"
    ).read_text(encoding="utf-8-sig")

    assert "window.confirm(" in source
