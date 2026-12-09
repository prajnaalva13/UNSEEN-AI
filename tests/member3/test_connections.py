from pathlib import Path

import pytest

from app import create_app

from backend.services.connection_preview import (
    get_connection_preview,
)


@pytest.fixture
def client(tmp_path):

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "connection-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "connections.db"),
    })

    return app.test_client()


def test_five_connections():

    assert len(get_connection_preview()) == 5


def test_unique_connection_ids():

    items = get_connection_preview()

    assert len({
        item["id"] for item in items
    }) == len(items)


def test_connection_interests():

    for item in get_connection_preview():

        assert len(item["interests"]) >= 2

        assert all(
            isinstance(value, str) and value.strip()
            for value in item["interests"]
        )


def test_distinct_interests():

    for item in get_connection_preview():

        assert len(set(item["interests"])) >= 2


@pytest.mark.parametrize("field", [
    "title",
    "description",
    "reason",
    "first_step",
])
def test_required_fields(field):

    for item in get_connection_preview():

        assert isinstance(item[field], str)

        assert item[field].strip()


def test_connection_preview_api(client):

    response = client.get("/api/discovery/preview")

    assert response.status_code == 200

    result = response.get_json()["data"]

    assert len(result["unexpected_connections"]) == 5

    assert result["is_personalized"] is False


def test_dashboard_connection_container(client):

    response = client.get("/discoveries")

    assert b'id="connections-results"' in response.data


def test_connection_script_available(client):

    response = client.get(
        "/static/js/connections.js"
    )

    assert response.status_code == 200


def test_safe_connection_rendering():

    source = Path(
        "static/js/connections.js"
    ).read_text(encoding="utf-8-sig")

    assert "textContent" in source

    assert "innerHTML" not in source


def test_preview_renderer_integration():

    source = Path(
        "static/js/discoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "window.UnseenConnections.renderConnections(" in source


def test_connection_data_independence():

    first = get_connection_preview()

    first[0]["interests"].clear()

    second = get_connection_preview()

    assert len(second[0]["interests"]) >= 2
