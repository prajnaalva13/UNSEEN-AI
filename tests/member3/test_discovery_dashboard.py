import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "discovery-test-secret",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "discovery.db"),
    })

    return app.test_client()


def test_dashboard_loads(client):

    response = client.get("/discoveries")

    assert response.status_code == 200

    assert b"My Discoveries" in response.data


@pytest.mark.parametrize("heading", [
    b"Hidden Strengths",
    b"Your Interests",
    b"New Opportunities",
    b"Unexpected Connections",
    b"Your Action Roadmap",
])
def test_dashboard_sections(client, heading):

    response = client.get("/discoveries")

    assert heading in response.data


def test_dashboard_stylesheet(client):

    response = client.get(
        "/static/css/discoveries.css"
    )

    assert response.status_code == 200


def test_dashboard_links_to_chat(client):

    response = client.get("/discoveries")

    assert b'href="/chat"' in response.data


def test_dashboard_empty_state(client):

    response = client.get("/discoveries")

    assert b"No discoveries yet." in response.data


def test_dashboard_exploratory_disclaimer(client):

    response = client.get("/discoveries")

    assert b"exploratory suggestions" in response.data


def test_dashboard_security_headers(client):

    response = client.get("/discoveries")

    assert "Content-Security-Policy" in response.headers

    assert response.headers["X-Frame-Options"] == "DENY"


def test_existing_chatbot_still_loads(client):

    assert client.get("/chat").status_code == 200
