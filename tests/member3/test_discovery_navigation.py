"""Chatbot and discovery navigation integration tests."""

from pathlib import Path
from uuid import uuid4

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "navigation-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "navigation.db"),
    })


@pytest.fixture
def client(app):

    return app.test_client()


def test_chat_discovery_navigation(client):

    response = client.get("/chat")

    assert response.status_code == 200

    assert b'data-discovery-navigation="discoveries"' in response.data


def test_chat_roadmap_navigation(client):

    response = client.get("/chat")

    assert b'data-discovery-navigation="roadmap"' in response.data


def test_chat_navigation_script(client):

    response = client.get("/chat")

    assert b"discoveryNavigation.js" in response.data


def test_discovery_conversation_selector(client):

    response = client.get("/discoveries")

    assert response.status_code == 200

    assert b'id="discovery-conversation-select"' in response.data


def test_selection_status_accessibility(client):

    response = client.get("/discoveries")

    assert b'id="discovery-conversation-status"' in response.data

    assert b'aria-live="polite"' in response.data


def test_dashboard_database_service(client):

    response = client.get("/discoveries")

    assert b"databaseService.js" in response.data


def test_dashboard_selection_service(client):

    response = client.get("/discoveries")

    assert b"discoverySelection.js" in response.data


def test_dashboard_script_order(client):

    page = client.get("/discoveries").data

    assert (
        page.index(b"databaseService.js")
        < page.index(b"discoverySelection.js")
    )

    assert (
        page.index(b"discoveryNavigation.js")
        < page.index(b"discoverySelection.js")
    )


@pytest.mark.parametrize(
    "filename",
    [
        "discoveryNavigation.js",
        "discoverySelection.js",
        "databaseService.js",
    ],
)
def test_navigation_assets(client, filename):

    response = client.get(
        f"/static/js/{filename}"
    )

    assert response.status_code == 200


def test_navigation_uses_active_conversation():

    source = Path(
        "static/js/discoveryNavigation.js"
    ).read_text(encoding="utf-8-sig")

    assert "UnseenHistory?.getActive()" in source

    assert "conversation_id" in source


def test_selection_uses_server_conversations():

    source = Path(
        "static/js/discoverySelection.js"
    ).read_text(encoding="utf-8-sig")

    assert "UnseenDatabase.list()" in source

    assert "conversations.find(" in source


def test_selection_event_available():

    source = Path(
        "static/js/discoverySelection.js"
    ).read_text(encoding="utf-8-sig")

    assert "unseen:conversation-selected" in source


def test_conversation_titles_render_as_text():

    source = Path(
        "static/js/discoverySelection.js"
    ).read_text(encoding="utf-8-sig")

    assert "option.textContent" in source

    assert "innerHTML" not in source


def test_dashboard_accepts_conversation_url(client):

    response = client.get(
        f"/discoveries?conversation_id={uuid4()}"
    )

    assert response.status_code == 200


def test_conversation_list_is_private(app, client):

    response = client.post(
        "/api/conversations",
        json={"title": "Private conversation"},
    )

    assert response.status_code == 201

    outsider = app.test_client()

    result = outsider.get(
        "/api/conversations"
    ).get_json()["data"]

    assert result == []


def test_navigation_does_not_create_discoveries(client):

    response = client.post(
        "/api/conversations",
        json={},
    )

    cid = response.get_json()["data"]["id"]

    assert client.get(
        f"/discoveries?conversation_id={cid}"
    ).status_code == 200

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404
