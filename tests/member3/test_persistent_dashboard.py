"""Persistent discovery dashboard integration tests."""

from pathlib import Path

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "persistent-dashboard-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "dashboard.db"),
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


def test_dashboard_api_script(client):

    page = client.get("/discoveries")

    assert page.status_code == 200

    assert b"discoveryAPI.js" in page.data


def test_dashboard_controller_script(client):

    page = client.get("/discoveries")

    assert b"persistentDiscoveries.js" in page.data


def test_dashboard_script_order(client):

    page = client.get("/discoveries").data

    for filename in (
        b"discoveryAPI.js",
        b"discoverySelection.js",
        b"discoveries.js",
    ):

        assert (
            page.index(filename)
            < page.index(b"persistentDiscoveries.js")
        )


@pytest.mark.parametrize(
    "filename",
    [
        "discoveryAPI.js",
        "persistentDiscoveries.js",
    ],
)
def test_dashboard_assets(client, filename):

    assert client.get(
        f"/static/js/{filename}"
    ).status_code == 200


def test_missing_discovery(client, cid):

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_explicit_preview_creation(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    assert response.status_code == 201

    data = response.get_json()["data"]

    assert data["conversation_id"] == cid

    assert data["result"]["is_personalized"] is False


def test_saved_discovery_retrieval(client, cid):

    saved = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).get_json()["data"]

    response = client.get(
        f"/api/discoveries/{cid}"
    )

    assert response.status_code == 200

    assert response.get_json()["data"] == saved


def test_all_dashboard_collections_available(client, cid):

    response = client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    )

    result = response.get_json()["data"]["result"]

    for key in (
        "hidden_strengths",
        "interests",
        "opportunities",
        "unexpected_connections",
        "action_roadmap",
    ):

        assert isinstance(result[key], list)

        assert result[key]


def test_duplicate_preview_not_created(client, cid):

    assert client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).status_code == 201

    assert client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).status_code == 409


def test_dashboard_results_are_private(app, client, cid):

    assert client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).status_code == 201

    outsider = app.test_client()

    assert outsider.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_dashboard_switching_conversations(client, cid):

    second = client.post(
        "/api/conversations",
        json={},
    ).get_json()["data"]["id"]

    assert client.post(
        f"/api/discoveries/{cid}/preview",
        json={},
    ).status_code == 201

    assert client.get(
        f"/api/discoveries/{second}"
    ).status_code == 404

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 200


def test_temporary_preview_listener_guard():

    source = Path(
        "static/js/discoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "if (window.UnseenPersistentDiscoveries) return;" in source


def test_stale_response_protection_present():

    source = Path(
        "static/js/persistentDiscoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "version !== requestVersion" in source


def test_controller_clears_previous_results():

    source = Path(
        "static/js/persistentDiscoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "renderStrengths([])" in source

    assert "renderInterests([])" in source

    assert "setOpportunities([])" in source

    assert "renderConnections([])" in source

    assert "setRoadmap([])" in source


def test_controller_labels_example_results():

    source = Path(
        "static/js/persistentDiscoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "not personalized results" in source


def test_discovery_api_has_timeout():

    source = Path(
        "static/js/discoveryAPI.js"
    ).read_text(encoding="utf-8-sig")

    assert "AbortController" in source

    assert "clearTimeout" in source


def test_controller_uses_safe_status_rendering():

    source = Path(
        "static/js/persistentDiscoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "status.textContent" in source

    assert "innerHTML" not in source


def test_dashboard_page_does_not_create_discovery(client, cid):

    assert client.get(
        f"/discoveries?conversation_id={cid}"
    ).status_code == 200

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404


def test_discovery_loaded_event_available():

    source = Path(
        "static/js/persistentDiscoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "unseen:discovery-loaded" in source
