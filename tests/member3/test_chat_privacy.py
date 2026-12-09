"""Verify consent enforcement before external AI execution."""

import pytest
from unittest.mock import Mock
from app import create_app


@pytest.fixture
def setup(tmp_path):
    engine = Mock(return_value={
        "reply": "What would you enjoy creating?",
        "follow_up_questions": [],
        "extracted_interests": ["technology"],
        "extracted_strengths": [],
        "discovery_ready": False,
    })

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "privacy-test-secret",
        "DATABASE_PATH": str(tmp_path / "privacy.db"),
        "APP_MODE": "live",
        "ENABLE_MEMBER1_ENGINE": True,
        "CONVERSATION_ENGINE_CALLABLE": engine,
    })

    client = app.test_client()

    response = client.post("/api/conversations", json={})
    assert response.status_code == 201

    cid = response.get_json()["data"]["id"]

    return app, client, engine, cid


def send(client, cid, **extra):
    return client.post("/api/chat", json={
        "conversation_id": cid,
        "message": "I enjoy coding.",
        "history": [],
        **extra,
    })


def test_missing_consent(setup):
    app, client, engine, cid = setup

    response = send(client, cid)

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "AI_CONSENT_REQUIRED"

    engine.assert_not_called()


@pytest.mark.parametrize("consent", [
    False, None, "true", "yes", 1, [], {}
])
def test_invalid_consent(setup, consent):
    app, client, engine, cid = setup

    response = send(
        client, cid,
        external_ai_consent=consent,
    )

    assert response.status_code == 403

    engine.assert_not_called()


def test_explicit_consent(setup):
    app, client, engine, cid = setup

    response = send(
        client, cid,
        external_ai_consent=True,
    )

    assert response.status_code == 200

    engine.assert_called_once()


def test_declined_message_not_saved(setup):
    app, client, engine, cid = setup

    assert send(
        client, cid,
        external_ai_consent=False,
    ).status_code == 403

    response = client.get(f"/api/conversations/{cid}")

    assert response.get_json()["data"]["messages"] == []

    engine.assert_not_called()


def test_consent_not_reused(setup):
    app, client, engine, cid = setup

    assert send(
        client, cid,
        external_ai_consent=True,
    ).status_code == 200

    assert send(client, cid).status_code == 403

    engine.assert_called_once()


def test_unauthorized_access(setup):
    app, client, engine, cid = setup

    outsider = app.test_client()

    response = send(
        outsider, cid,
        external_ai_consent=True,
    )

    assert response.status_code == 404

    engine.assert_not_called()


def test_mock_mode_without_consent(setup):
    app, client, engine, cid = setup

    app.config["APP_MODE"] = "mock"

    assert send(client, cid).status_code == 200

    engine.assert_not_called()


def test_gemini_mode_label(setup):
    app, client, engine, cid = setup

    page = client.get("/chat").get_data(as_text=True)

    assert 'data-external-ai="true"' in page
    assert "Gemini AI mode" in page

    engine.assert_not_called()


def test_mock_mode_label(setup):
    app, client, engine, cid = setup

    app.config["APP_MODE"] = "mock"

    page = client.get("/chat").get_data(as_text=True)

    assert 'data-external-ai="false"' in page
    assert "Mock AI mode" in page

    engine.assert_not_called()
