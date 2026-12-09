"""Discovery persistence, privacy and concurrency verification."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

from app import create_app

from backend.database.connection import (
    database_session,
)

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
        "SECRET_KEY": "discovery-audit-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "audit.db"),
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


def task_payload(saved, index=0, completed=True):

    return {
        "revision": saved["revision"],
        "stage_id": saved["result"]["action_roadmap"][0]["id"],
        "task_index": index,
        "completed": completed,
    }


def get_saved(client, cid):

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert response.status_code == 200

    return response.get_json()["data"]


def copy_session(app, source, destination):

    name = app.config["SESSION_COOKIE_NAME"]

    cookie = source.get_cookie(name)

    assert cookie is not None

    destination.set_cookie(
        cookie.key,
        cookie.value,
    )


def restart_application(app):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": app.config["SECRET_KEY"],
        "APP_MODE": app.config["APP_MODE"],
        "DATABASE_PATH": app.config["DATABASE_PATH"],
    })


def test_discoveries_survive_restart(app, client, cid, saved):

    restarted = restart_application(app)

    with restarted.test_client() as new_client:

        copy_session(app, client, new_client)

        stored = get_saved(new_client, cid)

        assert stored == saved


def test_progress_survives_restart(app, client, cid, saved):

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    )

    assert response.status_code == 200

    restarted = restart_application(app)

    with restarted.test_client() as new_client:

        copy_session(app, client, new_client)

        stored = get_saved(new_client, cid)

        assert len(stored["completed_tasks"]) == 1

        assert stored["completed_tasks"][0]["task_index"] == 0


def test_restart_without_session_denied(app, cid, saved):

    restarted = restart_application(app)

    with restarted.test_client() as outsider:

        response = outsider.get(
            f"/api/discoveries/{cid}"
        )

        assert response.status_code == 404


def test_tampered_session_denied(app, client, cid, saved):

    name = app.config["SESSION_COOKIE_NAME"]

    cookie = client.get_cookie(name)

    assert cookie is not None

    outsider = app.test_client()

    outsider.set_cookie(
        name,
        cookie.value + "tampered",
    )

    assert outsider.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_concurrent_preview_creation(app, client, cid):

    workers = 4

    barrier = Barrier(workers)

    def create_preview():

        with app.test_client() as worker:

            copy_session(app, client, worker)

            barrier.wait(timeout=10)

            response = worker.post(
                f"/api/discoveries/{cid}/preview",
                json={},
            )

            return response.status_code

    with ThreadPoolExecutor(max_workers=workers) as executor:

        statuses = list(
            executor.map(
                lambda _: create_preview(),
                range(workers),
            )
        )

    assert statuses.count(201) == 1

    assert statuses.count(409) == workers - 1

    with database_session(
        app.config["DATABASE_PATH"]
    ) as connection:

        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM discovery_results
            WHERE conversation_id = ?
            """,
            (cid,),
        ).fetchone()[0]

    assert count == 1


def test_concurrent_task_updates(app, client, cid, saved):

    workers = 3

    barrier = Barrier(workers)

    def complete_task(index):

        with app.test_client() as worker:

            copy_session(app, client, worker)

            barrier.wait(timeout=10)

            response = worker.patch(
                f"/api/discoveries/{cid}/progress",
                json=task_payload(saved, index),
            )

            return response.status_code

    with ThreadPoolExecutor(max_workers=workers) as executor:

        statuses = list(
            executor.map(
                complete_task,
                range(workers),
            )
        )

    assert statuses == [200, 200, 200]

    stored = get_saved(client, cid)

    assert len(stored["completed_tasks"]) == 3

    assert {
        task["task_index"]
        for task in stored["completed_tasks"]
    } == {0, 1, 2}


def test_concurrent_duplicate_task(app, client, cid, saved):

    workers = 4

    barrier = Barrier(workers)

    def complete_task():

        with app.test_client() as worker:

            copy_session(app, client, worker)

            barrier.wait(timeout=10)

            response = worker.patch(
                f"/api/discoveries/{cid}/progress",
                json=task_payload(saved),
            )

            return response.status_code

    with ThreadPoolExecutor(max_workers=workers) as executor:

        statuses = list(
            executor.map(
                lambda _: complete_task(),
                range(workers),
            )
        )

    assert statuses == [200] * workers

    stored = get_saved(client, cid)

    assert len(stored["completed_tasks"]) == 1


def test_independent_user_discoveries(app, client, cid, saved):

    outsider = app.test_client()

    response = outsider.post(
        "/api/conversations",
        json={},
    )

    other_id = response.get_json()["data"]["id"]

    response = outsider.post(
        f"/api/discoveries/{other_id}/preview",
        json={},
    )

    assert response.status_code == 201

    other_saved = response.get_json()["data"]

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 200

    assert get_saved(
        outsider, other_id
    )["completed_tasks"] == []

    assert other_saved["revision"] != saved["revision"]

    assert outsider.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404

    assert client.get(
        f"/api/discoveries/{other_id}"
    ).status_code == 404


def test_independent_conversations(client, cid, saved):

    response = client.post(
        "/api/conversations",
        json={},
    )

    other_id = response.get_json()["data"]["id"]

    assert client.post(
        f"/api/discoveries/{other_id}/preview",
        json={},
    ).status_code == 201

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 200

    assert get_saved(
        client, other_id
    )["completed_tasks"] == []


def test_invalid_update_preserves_data(client, cid, saved):

    payload = task_payload(saved)

    payload["task_index"] = 9999

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    )

    assert response.status_code == 400

    assert get_saved(client, cid) == saved


def test_invalid_reset_preserves_progress(client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 200

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": str(uuid4())},
    )

    assert response.status_code == 409

    assert len(
        get_saved(client, cid)["completed_tasks"]
    ) == 1


def test_replacement_rejects_old_progress(app, client, cid, saved):

    with client.session_transaction() as session:

        owner = session["owner_id"]

    revision = save_discovery(
        app.config["DATABASE_PATH"],
        owner,
        cid,
        get_discovery_preview(),
    )

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    )

    assert response.status_code == 409

    stored = get_saved(client, cid)

    assert stored["revision"] == revision

    assert stored["completed_tasks"] == []


def test_sql_like_stage_id_rejected(client, cid, saved):

    payload = task_payload(saved)

    payload["stage_id"] = "' OR 1=1 --"

    response = client.patch(
        f"/api/discoveries/{cid}/progress",
        json=payload,
    )

    assert response.status_code == 400

    assert get_saved(client, cid) == saved


def test_cross_site_preview_denied(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
        headers={
            "Origin": "https://untrusted.example",
        },
    )

    assert response.status_code == 403

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_cross_site_reset_denied(client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 200

    response = client.post(
        f"/api/discoveries/{cid}/progress/reset",
        json={"revision": saved["revision"]},
        headers={
            "Origin": "https://untrusted.example",
        },
    )

    assert response.status_code == 403

    assert len(
        get_saved(client, cid)["completed_tasks"]
    ) == 1


def test_private_discovery_headers(client, cid, saved):

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert "no-store" in response.headers["Cache-Control"]

    assert response.headers["X-Content-Type-Options"] == "nosniff"

    assert response.headers["X-Frame-Options"] == "DENY"


def test_no_owner_identifier_in_response(client, cid, saved):

    with client.session_transaction() as session:

        owner = session["owner_id"]

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert owner.encode() not in response.data


def test_cascade_deletion_integrity(app, client, cid, saved):

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 200

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    with database_session(
        app.config["DATABASE_PATH"]
    ) as connection:

        for table in (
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

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"


def test_deleted_discovery_cannot_receive_progress(client, cid, saved):

    assert client.delete(
        f"/api/conversations/{cid}"
    ).status_code == 200

    assert client.patch(
        f"/api/discoveries/{cid}/progress",
        json=task_payload(saved),
    ).status_code == 404


def test_example_data_remains_non_personalized(client, cid, saved):

    stored = get_saved(client, cid)

    assert stored["result"]["mode"] == "mock"

    assert stored["result"]["is_personalized"] is False
