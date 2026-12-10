"""UNSEEN AI Flask application."""

from flask import Flask, jsonify, render_template
from werkzeug.exceptions import HTTPException

from backend.config import Config
from backend.routes.api import api
from backend.routes.chat import chat
from backend.integration.contracts import error_response


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not configured.")


    if (
        app.config.get("APP_MODE") == "live"
        and app.config.get("ENABLE_MEMBER1_ENGINE")
        and app.config.get("CONVERSATION_ENGINE_CALLABLE") is None
    ):
        from backend.integration.member1_adapter import (
            create_conversation_adapter,
        )

        app.config["CONVERSATION_ENGINE_CALLABLE"] = (
            create_conversation_adapter(mode="gemini")
        )

    from backend.request_security import register_request_security

    register_request_security(app)

    from backend.browser_security import register_browser_security

    register_browser_security(app)

    app.register_blueprint(api)

    from backend.routes.discovery import discovery

    app.register_blueprint(discovery)

    from backend.routes.discovery_storage import discovery_storage
    app.register_blueprint(discovery_storage)
    from backend.routes.conversations import conversations_api
    app.register_blueprint(conversations_api)
    app.register_blueprint(chat)

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            400: "The request is invalid.",
            401: "Authentication is required.",
            403: "Access is not permitted.",
            404: "The requested resource was not found.",
            405: "This request method is not permitted.",
            413: "The request exceeds the permitted size.",
            415: "The request content type is unsupported.",
            429: "Too many requests. Please try again later.",
            500: "An unexpected error occurred.",
            503: "The service is temporarily unavailable.",
        }

        response = error.get_response()

        response.set_data(app.json.dumps(error_response(
            f"HTTP_{error.code}",
            messages.get(
                error.code,
                "The request could not be completed."
            ),
        )))

        response.content_type = "application/json"

        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unexpected application error")
        return jsonify(error_response(
            "INTERNAL_ERROR",
            "An unexpected error occurred.",
        )), 500


    app.config["DISCOVERY_PROCESSING_MODE"] = "unknown"

    # Register the local Member 2 discovery engine in live mode.
    if app.config.get("APP_MODE") == "live" and app.config.get("DISCOVERY_ENGINE_CALLABLE") is None:
        from backend.integration.member2_adapter import create_discovery_adapter

        app.config["DISCOVERY_ENGINE_CALLABLE"] = create_discovery_adapter()
        app.config["DISCOVERY_PROCESSING_MODE"] = "local"

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000)
