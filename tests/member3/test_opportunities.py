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
        "SECRET_KEY": "opportunity-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "opportunity.db"),
    })

    return app.test_client()


def test_four_opportunities():

    assert len(get_opportunity_preview()) == 4


def test_supported_categories():

    categories = {
        item["category"]
        for item in get_opportunity_preview()
    }

    assert categories == {
        "career",
        "project",
        "learning",
        "business",
    }


def test_unique_opportunity_ids():

    items = get_opportunity_preview()

    assert len({
        item["id"] for item in items
    }) == len(items)


@pytest.mark.parametrize("field", [
    "title",
    "description",
    "reason",
    "category",
])
def test_required_fields(field):

    for item in get_opportunity_preview():

        assert isinstance(item[field], str)

        assert item[field].strip()


def test_action_steps():

    for item in get_opportunity_preview():

        assert len(item["action_steps"]) >= 1

        assert all(
            isinstance(step, str) and step.strip()
            for step in item["action_steps"]
        )


def test_preview_api_contains_opportunities(client):

    response = client.get("/api/discovery/preview")

    assert response.status_code == 200

    result = response.get_json()["data"]

    assert len(result["opportunities"]) == 4

    assert result["is_personalized"] is False


def test_dashboard_opportunity_container(client):

    response = client.get("/discoveries")

    assert b'id="opportunities-results"' in response.data


@pytest.mark.parametrize("category", [
    "all",
    "career",
    "project",
    "learning",
    "business",
])
def test_category_filter_markup(client, category):

    response = client.get("/discoveries")

    marker = f'data-category="{category}"'.encode()

    assert marker in response.data


def test_opportunity_script_available(client):

    response = client.get(
        "/static/js/opportunities.js"
    )

    assert response.status_code == 200


def test_safe_opportunity_rendering():

    source = Path(
        "static/js/opportunities.js"
    ).read_text(encoding="utf-8-sig")

    assert "textContent" in source

    assert "innerHTML" not in source


def test_preview_renderer_integration():

    source = Path(
        "static/js/discoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "window.UnseenOpportunities.setOpportunities(" in source
