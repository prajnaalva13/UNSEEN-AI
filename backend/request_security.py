"""API request validation and browser request protection."""

from uuid import UUID

from flask import request, jsonify

from backend.integration.contracts import error_response


MAX_HISTORY_ITEMS = 100
MAX_HISTORY_CONTENT = 50000


def valid_conversation_id(value):
    if not isinstance(value, str) or len(value) != 36:
        return False

    try:
        parsed = UUID(value)

        return (
            parsed.version == 4
            and str(parsed) == value
        )

    except (ValueError, TypeError, AttributeError):
        return False


def validate_history(history):
    if not isinstance(history, list):
        return False

    if len(history) > MAX_HISTORY_ITEMS:
        return False

    for item in history:

        if not isinstance(item, dict):
            return False

        if item.get("role") not in ("user", "assistant"):
            return False

        content = item.get("content")

        if not isinstance(content, str):
            return False

        if not content.strip():
            return False

        if len(content) > MAX_HISTORY_CONTENT:
            return False

        if item["role"] == "user" and len(content) > 4000:
            return False

    return True


def reject(code, message, status):
    return jsonify(error_response(code, message)), status


def register_request_security(app):

    @app.before_request
    def protect_api_requests():

        if not request.path.startswith("/api/"):
            return None

        # Preserve Flask's native routing errors.
        if request.routing_exception is not None:
            return None

        if request.method not in (
            "POST", "PUT", "PATCH", "DELETE"
        ):
            return None

        fetch_site = request.headers.get(
            "Sec-Fetch-Site", ""
        ).lower()

        if fetch_site == "cross-site":
            return reject(
                "CROSS_SITE_REQUEST",
                "Cross-site requests are not permitted.",
                403
            )

        origin = request.headers.get("Origin")

        if origin is not None:
            expected_origin = request.host_url.rstrip("/")

            if origin != expected_origin:
                return reject(
                    "INVALID_ORIGIN",
                    "Request origin is not permitted.",
                    403
                )

        if request.method in ("POST", "PUT", "PATCH"):

            if not request.is_json:
                return reject(
                    "INVALID_CONTENT_TYPE",
                    "A JSON request is required.",
                    400
                )

        return None
