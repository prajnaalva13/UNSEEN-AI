from app import create_app


def get_client():
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "APP_MODE": "mock",
    }).test_client()


def test_homepage_theme_script():
    assert b"js/theme.js" in get_client().get("/").data


def test_chat_theme_script():
    assert b"js/theme.js" in get_client().get("/chat").data


def test_theme_persistence():
    response = get_client().get("/static/js/theme.js")
    assert response.status_code == 200
    assert b"localStorage" in response.data
    assert b"unseen-theme" in response.data


def test_theme_styles():
    response = get_client().get("/static/css/main.css")
    assert b'html[data-theme="light"]' in response.data
    assert b".theme-toggle" in response.data
