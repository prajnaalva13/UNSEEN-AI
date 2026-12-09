import pytest

from app import create_app

from backend.services.discovery_preview import (
    get_discovery_preview,
)


@pytest.fixture
def app(tmp_path):

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "discovery-preview-test",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "preview.db"),
    })


def test_preview_is_not_personalized():

    result = get_discovery_preview()

    assert result["mode"] == "mock"

    assert result["is_personalized"] is False


def test_preview_strengths():

    strengths = get_discovery_preview()[
        "hidden_strengths"
    ]

    assert len(strengths) == 3

    for strength in strengths:

        assert strength["title"]
        assert strength["description"]
        assert strength["evidence"]


def test_preview_interests():

    interests = get_discovery_preview()["interests"]

    assert len(interests) == 5

    assert all(
        isinstance(item, str)
        for item in interests
    )


def test_preview_recommendations_are_illustrative():

    result = get_discovery_preview()

    assert result["is_personalized"] is False

    assert len(result["opportunities"]) == 4

    assert len(result["action_roadmap"]) == 5


def test_preview_api(app):

    response = app.test_client().get(
        "/api/discovery/preview"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["success"] is True

    assert result["data"]["is_personalized"] is False


def test_preview_disabled_outside_mock_mode(app):

    app.config["APP_MODE"] = "live"

    response = app.test_client().get(
        "/api/discovery/preview"
    )

    assert response.status_code == 503


def test_preview_not_cached(app):

    response = app.test_client().get(
        "/api/discovery/preview"
    )

    assert "no-store" in response.headers["Cache-Control"]


def test_dashboard_preview_controls(app):

    response = app.test_client().get("/discoveries")

    assert b"load-discovery-preview" in response.data

    assert b"strengths-results" in response.data

    assert b"interests-results" in response.data


def test_dashboard_script_available(app):

    response = app.test_client().get(
        "/static/js/discoveries.js"
    )

    assert response.status_code == 200


def test_safe_text_rendering():

    from pathlib import Path

    source = Path(
        "static/js/discoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "textContent" in source

    assert "innerHTML" not in source
