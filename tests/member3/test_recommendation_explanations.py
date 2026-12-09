from pathlib import Path

import pytest

from app import create_app

from backend.services.opportunity_preview import (
    get_opportunity_preview,
)


@pytest.fixture
def client(tmp_path):

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "explanation-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "explanations.db"),
    })

    return app.test_client()


@pytest.fixture
def renderer():

    return Path(
        "static/js/opportunities.js"
    ).read_text(encoding="utf-8-sig")


def test_all_opportunities_have_explanations():

    for item in get_opportunity_preview():

        assert isinstance(item["reason"], str)

        assert item["reason"].strip()


def test_all_opportunities_have_action_steps():

    for item in get_opportunity_preview():

        assert len(item["action_steps"]) >= 1

        assert all(
            isinstance(step, str) and step.strip()
            for step in item["action_steps"]
        )


def test_explanations_available_through_api(client):

    response = client.get("/api/discovery/preview")

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert data["is_personalized"] is False

    for item in data["opportunities"]:

        assert item["reason"]

        assert item["action_steps"]


def test_explanation_renderer_exists(renderer):

    assert "function createExplanation(opportunity)" in renderer


def test_native_expandable_details(renderer):

    assert '"details"' in renderer

    assert '"summary"' in renderer


def test_explanation_attached_to_card(renderer):

    assert "createExplanation(opportunity)" in renderer

    assert "card.appendChild(" in renderer


def test_missing_explanation_fallback(renderer):

    assert "No supporting explanation is available yet." in renderer


def test_action_step_validation(renderer):

    assert "Array.isArray(opportunity.action_steps)" in renderer


def test_exploratory_disclaimer(renderer):

    assert "exploratory suggestion" in renderer

    assert "verified assessment" in renderer


def test_safe_explanation_rendering(renderer):

    assert "textContent" in renderer

    assert "innerHTML" not in renderer


def test_explanation_styles():

    css = Path(
        "static/css/discoveries.css"
    ).read_text(encoding="utf-8-sig")

    assert ".recommendation-details" in css

    assert ".recommendation-summary" in css

    assert ".recommendation-steps" in css


def test_dashboard_remains_available(client):

    assert client.get("/discoveries").status_code == 200

    assert client.get(
        "/static/js/opportunities.js"
    ).status_code == 200
