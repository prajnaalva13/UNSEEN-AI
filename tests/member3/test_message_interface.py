from app import create_app


def get_client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    })
    return app.test_client()


def test_starter_cards_enabled():
    response = get_client().get("/chat")
    assert response.status_code == 200
    assert response.data.count(b'class="starter-card"') == 4
    assert b'class="starter-card" disabled' not in response.data


def test_message_rendering():
    response = get_client().get("/static/js/chat.js")
    assert response.status_code == 200
    assert b"message-bubble" in response.data
    assert b"message-avatar" in response.data
    assert b'text.textContent = message.content' in response.data


def test_starter_integration():
    response = get_client().get("/static/js/chat.js")
    assert b'querySelectorAll(".starter-card")' in response.data
    assert b'sendMessage(prompt)' in response.data


def test_message_styles():
    response = get_client().get("/static/css/chat.css")
    assert response.status_code == 200
    assert b".message-bubble" in response.data
    assert b".chat-message.user" in response.data
