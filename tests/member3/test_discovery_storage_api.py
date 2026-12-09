from uuid import uuid4

import pytest

from app import create_app

from backend.database.discovery_repository import (
    save_discovery,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "discovery-api-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "discovery_api.db"),
    })


@pytest.fixture
def client(app):

    return app.test_client()


@pytest.fixture
def cid(client):

    response = client.post(
        "/api/conversations",
        json={},
    )

    assert response.status_code == 201

    return response.get_json()["data"]["id"]


@pytest.fixture
def saved(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 201

    return response.get_json()["data"]


def progress_payload(saved):

    return {
        "revision": saved["revision"],
        "stage_id": saved["result"]["action_roadmap"][0]["id"],
        "task_index": 0,
        "completed": True,
    }


def test_save_preview(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 201

    data = response.get_json()["data"]

    assert data["conversation_id"] == cid

    assert data["result"]["is_personalized"] is False


def test_retrieve_saved(client, cid, saved):

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert response.status_code == 200

    assert response.get_json()["data"] == saved


def test_missing_discovery(client, cid):

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_duplicate_preview_denied(client, cid, saved):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 409

    stored = client.get(
        f"/api/discoveries/{cid}"
    ).get_json()["data"]

    assert stored["revision"] == saved["revision"]


def test_preview_payload_cannot_supply_results(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={"is_personalized": True},
    )

    assert response.status_code == 400


def test_preview_disabled(app, client, cid):

    app.config["APP_MODE"] = "live"

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 503


def test_unknown_conversation(client):

    response = client.post(
        f"/api/discoveries/{uuid4()}/preview",
        json={},
    )

    assert response.status_code == 404


def test_invalid_conversation_id(client):

    assert client.get(
        "/api/discoveries/invalid"
    ).status_code == 400


def test_complete_task(client, cid, saved):

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=progress_payload(saved),
    )

    assert response.status_code == 200

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 1


def test_uncomplete_task(client, cid, saved):

    payload = progress_payload(saved)

    url = f"/api/discoveries/{cid}/progress"

    assert client.patch(
        url, json=payload
    ).status_code == 200

    payload["completed"] = False

    response = client.patch(url, json=payload)

    assert response.status_code == 200

    assert response.get_json()["data"]["completed_tasks"] == []


def test_duplicate_completion(client, cid, saved):

    url = f"/api/discoveries/{cid}/progress"

    for _ in range(2):

        response = client.patch(
            url,
            json=progress_payload(saved),
        )

        assert response.status_code == 200

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 1


def test_reset_progress(client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=progress_payload(saved),
    ).status_code == 200

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
    )

    assert response.status_code == 200

    assert response.get_json()["data"]["completed_tasks"] == []


@pytest.mark.parametrize("index", [-1, 999, True, "0"])
def test_invalid_task_index(client, cid, saved, index):

    payload = progress_payload(saved)

    payload["task_index"] = index

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    ).status_code == 400


def test_invalid_completion(client, cid, saved):

    payload = progress_payload(saved)

    payload["completed"] = "true"

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    ).status_code == 400


def test_invalid_stage(client, cid, saved):

    payload = progress_payload(saved)

    payload["stage_id"] = "missing-stage"

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    ).status_code == 400


def test_stale_revision(client, cid, saved):

    payload = progress_payload(saved)

    payload["revision"] = str(uuid4())

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    )

    assert response.status_code == 409

    assert response.get_json()["error"]["code"] == "STALE_REVISION"


def test_invalid_revision(client, cid, saved):

    payload = progress_payload(saved)

    payload["revision"] = "invalid"

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    ).status_code == 400


def test_missing_progress_fields(client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json={},
    ).status_code == 400


def test_extra_progress_fields(client, cid, saved):

    payload = progress_payload(saved)

    payload["owner_id"] = "untrusted-owner"

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    ).status_code == 400


def test_invalid_reset_payload(client, cid, saved):

    assert client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={},
    ).status_code == 400


def test_cross_owner_retrieval(app, cid, saved):

    outsider = app.test_client()

    assert outsider.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_cross_owner_preview_creation(app, cid):

    outsider = app.test_client()

    assert outsider.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).status_code == 404


def test_cross_owner_progress_update(app, cid, saved):

    outsider = app.test_client()

    assert outsider.patch(
        f"/api/discoveries/{cid}/progress",
        json=progress_payload(saved),
    ).status_code == 404


def test_cross_owner_reset(app, cid, saved):

    outsider = app.test_client()

    assert outsider.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
    ).status_code == 404


def test_cross_site_progress_denied(client, cid, saved):

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=progress_payload(saved),
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 403


def test_private_response_not_cached(client, cid, saved):

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert "no-store" in response.headers["Cache-Control"]


def test_deleted_conversation(client, cid, saved):

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_progress_persists_between_requests(client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=progress_payload(saved),
    ).status_code == 200

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert len(
        response.get_json()["data"]["completed_tasks"]
    ) == 1


def test_create_only_protects_existing_result(app, client, cid, saved):

    with client.session_transaction() as session:

        owner = session["owner_id"]

    with pytest.raises(FileExistsError):

        save_discovery(
            app.config["DATABASE_PATH"],
            owner,
            cid,
            get_discovery_preview(),
            create_only=True,
        )

    stored = client.get(
        f"/api/discoveries/{cid}"
    ).get_json()["data"]

    assert stored["revision"] == saved["revision"]
