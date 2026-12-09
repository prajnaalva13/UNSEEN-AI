from pathlib import Path

from app import create_app


def test_database_service_exists():
    assert Path("static/js/databaseService.js").exists()


def test_persistent_history_exists():
    assert Path("static/js/persistentHistory.js").exists()


def test_database_service_endpoints():
    source = Path(
        "static/js/databaseService.js"
    ).read_text(encoding="utf-8-sig")

    assert "/api/conversations" in source
    assert 'method: "POST"' in source
    assert 'method: "DELETE"' in source


def test_chat_sends_conversation_id():
    source = Path(
        "static/js/chat.js"
    ).read_text(encoding="utf-8-sig")

    assert "conversation_id: conversationId" in source
    assert "await store.initialize()" in source
    assert "await store.select(conversationId)" in source


def test_chat_loads_database_scripts():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
    })

    with app.test_client() as client:
        response = client.get("/chat")

        assert response.status_code == 200
        assert b"databaseService.js" in response.data
        assert b"persistentHistory.js" in response.data

        assert (
            response.data.index(b"databaseService.js")
            < response.data.index(b"persistentHistory.js")
            < response.data.index(b"chat.js")
        )


def test_static_database_scripts_available():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
    })

    with app.test_client() as client:
        for name in [
            "databaseService.js",
            "persistentHistory.js",
        ]:
            response = client.get(f"/static/js/{name}")

            assert response.status_code == 200
