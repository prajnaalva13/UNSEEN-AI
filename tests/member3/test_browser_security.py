import pytest

from flask import abort

from app import create_app


@pytest.fixture
def app(tmp_path):

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "browser-security-test",
        "APP_MODE": "mock",
        "DATABASE_PATH": str(tmp_path / "browser.db"),
        "ENABLE_HSTS": False,
    })

    @application.get("/test/internal-error")
    def internal_error():
        raise RuntimeError("private-internal-information")

    @application.get("/test/http-error")
    def http_error():
        abort(
            500,
            description="private-http-information"
        )

    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.mark.parametrize("path", [
    "/",
    "/chat",
    "/api/health",
    "/api/info",
    "/api/conversations",
    "/nonexistent",
])
def test_security_headers(client, path):

    response = client.get(path)

    assert response.headers["X-Frame-Options"] == "DENY"

    assert (
        response.headers["X-Content-Type-Options"]
        == "nosniff"
    )

    assert "Content-Security-Policy" in response.headers

    assert "Permissions-Policy" in response.headers

    assert "Referrer-Policy" in response.headers


def test_csp_restricts_scripts(client):

    response = client.get("/chat")

    policy = response.headers["Content-Security-Policy"]

    assert "script-src 'self'" in policy
    assert "'unsafe-eval'" not in policy
    assert "object-src 'none'" in policy
    assert "frame-ancestors 'none'" in policy


def test_google_fonts_remain_allowed(client):

    policy = client.get(
        "/"
    ).headers["Content-Security-Policy"]

    assert "https://fonts.googleapis.com" in policy
    assert "https://fonts.gstatic.com" in policy


@pytest.mark.parametrize("path", [
    "/chat",
    "/api/health",
    "/api/conversations",
])
def test_private_response_not_cached(client, path):

    response = client.get(path)

    assert "no-store" in response.headers["Cache-Control"]
    assert "private" in response.headers["Cache-Control"]


def test_chat_response_not_cached(client):

    response = client.post(
        "/api/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]


def test_error_response_not_cached(client):

    response = client.post(
        "/api/chat",
        json={}
    )

    assert response.status_code == 400
    assert "no-store" in response.headers["Cache-Control"]


def test_internal_error_information_hidden(client):

    response = client.get("/test/internal-error")

    assert response.status_code == 500
    assert b"private-internal-information" not in response.data
    assert response.get_json()["error"]["code"] == "INTERNAL_ERROR"


def test_http_error_information_hidden(client):

    response = client.get("/test/http-error")

    assert response.status_code == 500
    assert b"private-http-information" not in response.data


def test_method_not_allowed_preserves_allow_header(client):

    response = client.post("/api/health")

    assert response.status_code == 405
    assert "GET" in response.headers["Allow"]


def test_hsts_disabled_for_local_http(client):

    response = client.get("/")

    assert "Strict-Transport-Security" not in response.headers


def test_hsts_enabled_for_production_https(app):

    app.config["ENABLE_HSTS"] = True

    response = app.test_client().get(
        "/",
        base_url="https://localhost"
    )

    assert (
        response.headers["Strict-Transport-Security"]
        == "max-age=31536000"
    )


def test_hsts_not_sent_over_http(app):

    app.config["ENABLE_HSTS"] = True

    response = app.test_client().get(
        "/",
        base_url="http://localhost"
    )

    assert "Strict-Transport-Security" not in response.headers


def test_browser_permissions_restricted(client):

    response = client.get("/chat")

    policy = response.headers["Permissions-Policy"]

    assert "camera=()" in policy
    assert "microphone=()" in policy
    assert "geolocation=()" in policy


def test_cross_origin_isolation_headers(client):

    response = client.get("/chat")

    assert (
        response.headers["Cross-Origin-Opener-Policy"]
        == "same-origin"
    )

    assert (
        response.headers["Cross-Origin-Resource-Policy"]
        == "same-origin"
    )
