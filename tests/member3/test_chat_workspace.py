from app import create_app


def get_client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    })

    return app.test_client()


def test_chat_workspace():
    response = get_client().get("/chat")
    assert response.status_code == 200
    assert b"Discovery Workspace" in response.data


def test_chat_stylesheet():
    response = get_client().get("/static/css/chat.css")
    assert response.status_code == 200


def test_chat_javascript():
    response = get_client().get("/static/js/chat.js")
    assert response.status_code == 200


def test_homepage_chat_navigation():
    response = get_client().get("/")
    assert response.status_code == 200
    assert response.data.count(b'href="/chat"') >= 2
