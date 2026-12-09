from app import create_app


def get_client():
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    }).test_client()


def test_manual_message_handler():
    response = get_client().get("/static/js/chat.js")
    assert response.status_code == 200
    assert b"function sendMessage(content)" in response.data


def test_keyboard_controls():
    response = get_client().get("/static/js/chat.js")
    assert b"event.shiftKey" in response.data
    assert b"event.preventDefault()" in response.data


def test_typing_indicator():
    response = get_client().get("/static/js/chat.js")
    assert b"showTypingIndicator" in response.data
    assert b"hideTypingIndicator" in response.data


def test_typing_styles():
    response = get_client().get("/static/css/chat.css")
    assert b"@keyframes typing-bounce" in response.data
