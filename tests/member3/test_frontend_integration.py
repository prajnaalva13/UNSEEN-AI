from app import create_app


def get_client():
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    }).test_client()


def test_fetch_integration():
    response = get_client().get("/static/js/chat.js")

    assert response.status_code == 200
    assert b'fetch("/api/chat"' in response.data
    assert b'async function sendMessage' in response.data
    assert b'JSON.stringify' in response.data


def test_assistant_response_integration():
    response = get_client().get("/static/js/chat.js")

    assert b'"assistant"' in response.data
    assert b"result.data.reply" in response.data


def test_processing_guard():
    response = get_client().get("/static/js/chat.js")

    assert b"isProcessing" in response.data
    assert b"setProcessing(true)" in response.data
    assert b"setProcessing(false)" in response.data


def test_timeout_and_error_handling():
    response = get_client().get("/static/js/chat.js")

    assert b"AbortController" in response.data
    assert b"showChatError" in response.data
    assert b"clearTimeout" in response.data


def test_mock_mode_visible():
    response = get_client().get("/chat")

    assert response.status_code == 200
    assert b"Mock AI mode" in response.data


def test_chat_api_response_contract():
    response = get_client().post("/api/chat", json={
        "message": "Hello",
        "history": []
    })

    assert response.status_code == 200

    result = response.get_json()

    assert result["success"] is True
    assert isinstance(result["data"]["reply"], str)
    assert result["data"]["reply"]
