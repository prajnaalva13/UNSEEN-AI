from app import create_app


def test_premium_chat_interface():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    })

    response = app.test_client().get("/chat")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    for element in [
        'id="chat-sidebar"',
        'id="new-chat"',
        'id="conversation-history"',
        'id="welcome-screen"',
        'id="messages-container"',
        'id="message-form"',
        'id="message-input"',
        'id="send-button"',
        'id="sidebar-toggle"',
    ]:
        assert element in html

    assert html.count('class="starter-card"') == 4
    assert "conversationHistory.js" in html
    assert "workspace-placeholder" not in html
