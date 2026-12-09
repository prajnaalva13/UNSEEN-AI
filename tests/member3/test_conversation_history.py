from app import create_app


def get_client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    })

    return app.test_client()


def test_history_script_available():
    response = get_client().get(
        "/static/js/conversationHistory.js"
    )

    assert response.status_code == 200
    assert b"sessionStorage" in response.data
    assert b"UnseenHistory" in response.data


def test_history_script_registered():
    response = get_client().get("/chat")

    assert response.status_code == 200
    assert b"conversationHistory.js" in response.data

    assert response.data.index(
        b"conversationHistory.js"
    ) < response.data.index(b"/static/js/chat.js")


def test_new_conversation_button_enabled():
    response = get_client().get("/chat")

    assert b'id="new-chat"' in response.data
    assert b'id="new-chat" disabled' not in response.data


def test_history_ui_integration():
    response = get_client().get("/static/js/chat.js")

    assert response.status_code == 200
    assert b"renderHistory" in response.data
    assert b"store.create()" in response.data
    assert b"store.remove(" in response.data
