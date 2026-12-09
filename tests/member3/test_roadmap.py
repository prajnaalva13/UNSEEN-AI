from pathlib import Path

import pytest

from app import create_app

from backend.services.roadmap_preview import (
    get_roadmap_preview,
)


@pytest.fixture
def client(tmp_path):

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "roadmap-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "roadmap.db"),
    })

    return app.test_client()


@pytest.fixture
def renderer():

    return Path(
        "static/js/roadmap.js"
    ).read_text(encoding="utf-8-sig")


def test_five_roadmap_stages():

    assert len(get_roadmap_preview()) == 5


def test_stage_order():

    assert [
        item["stage"]
        for item in get_roadmap_preview()
    ] == [
        "Explore",
        "Learn",
        "Experiment",
        "Reflect",
        "Grow",
    ]


def test_unique_stage_ids():

    items = get_roadmap_preview()

    assert len({
        item["id"] for item in items
    }) == len(items)


@pytest.mark.parametrize("field", [
    "title",
    "stage",
    "description",
    "duration",
])
def test_required_fields(field):

    for item in get_roadmap_preview():

        assert isinstance(item[field], str)

        assert item[field].strip()


def test_stage_tasks():

    for item in get_roadmap_preview():

        assert len(item["tasks"]) == 3

        assert all(
            isinstance(task, str) and task.strip()
            for task in item["tasks"]
        )


def test_total_tasks():

    assert sum(
        len(item["tasks"])
        for item in get_roadmap_preview()
    ) == 15


def test_roadmap_api(client):

    response = client.get("/api/discovery/preview")

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert len(data["action_roadmap"]) == 5

    assert data["is_personalized"] is False


def test_roadmap_data_independence():

    first = get_roadmap_preview()

    first[0]["tasks"].clear()

    assert len(
        get_roadmap_preview()[0]["tasks"]
    ) == 3


def test_roadmap_dashboard_container(client):

    response = client.get("/discoveries")

    assert b'id="roadmap-results"' in response.data


def test_progress_controls(client):

    response = client.get("/discoveries")

    assert b'id="roadmap-progress"' in response.data

    assert b'id="reset-roadmap-progress"' in response.data


def test_roadmap_script_available(client):

    assert client.get(
        "/static/js/roadmap.js"
    ).status_code == 200


def test_task_checkbox_renderer(renderer):

    assert 'checkbox.type = "checkbox"' in renderer

    assert 'checkbox.addEventListener("change"' in renderer


def test_progress_calculation(renderer):

    assert "Math.round((count / total) * 100)" in renderer


def test_reset_progress(renderer):

    assert "function resetProgress()" in renderer

    assert "completed.clear()" in renderer


def test_safe_roadmap_rendering(renderer):

    assert "textContent" in renderer

    assert "innerHTML" not in renderer


def test_preview_renderer_integration():

    source = Path(
        "static/js/discoveries.js"
    ).read_text(encoding="utf-8-sig")

    assert "window.UnseenRoadmap.setRoadmap(" in source


def test_persistent_progress_notice(client):
    response = client.get("/discoveries")

    assert response.status_code == 200

    content = " ".join(
        response.get_data(as_text=True).split()
    )

    assert (
        "Your roadmap progress is saved with "
        "your selected conversation."
    ) in content

    assert "Example progress is temporary." not in content
    assert "Reloading the page resets it." not in content
