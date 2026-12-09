from backend.request_security import valid_conversation_id, validate_history
from backend.session_security import get_session_owner
"""Core API endpoints for UNSEEN AI."""

from flask import Blueprint, jsonify, current_app

from backend.integration.contracts import (
    success_response,
    error_response,
)

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return jsonify(success_response({
        "application": "UNSEEN AI",
        "status": "healthy",
        "version": "1.0.0",
        "mode": current_app.config["APP_MODE"],
    }))


@api.get("/info")
def application_info():
    return jsonify(success_response({
        "name": "UNSEEN AI",
        "tagline": "Discover possibilities you never knew existed.",
        "features": [
            "Hidden Strength Discovery",
            "Opportunity Discovery",
            "Intelligent Conversations",
            "Unexpected Connections",
            "Personalised Recommendations",
            "Action Roadmap",
        ],
        "theme": "Neon Intelligence",
        "mode": current_app.config["APP_MODE"],
    }))


# Chat conversation endpoint

from flask import request, jsonify, current_app
from backend.services.mock_conversation import generate_mock_response


@api.route("/chat", methods=["POST"])
def chat_message():

    mode = current_app.config.get("APP_MODE")

    if mode not in ("mock", "live"):
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": "Live AI integration is not configured."
            }
        }), 503

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "INVALID_JSON",
                "message": "A JSON object is required."
            }
        }), 400

    message = payload.get("message")
    history = payload.get("history", [])

    if not isinstance(message, str) or not message.strip():
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "INVALID_MESSAGE",
                "message": "Please enter a valid message."
            }
        }), 400

    if len(message) > 4000:
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "MESSAGE_TOO_LONG",
                "message": "Maximum message length is 4000 characters."
            }
        }), 400

    if not isinstance(history, list):
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "INVALID_HISTORY",
                "message": "History must be a list."
            }
        }), 400

    conversation_id = payload.get("conversation_id")

    if conversation_id is not None:

        if not valid_conversation_id(conversation_id):
            return jsonify(error_response(
                "INVALID_CONVERSATION",
                "Invalid conversation ID."
            )), 400

        from backend.services.persistent_chat import (
            process_persistent_chat,
        )

        from backend.services.live_chat import process_live_chat

        from backend.integration.conversation_service import (
            ConversationEngineService,
        )

        from backend.integration.engine_adapter import (
            IntegrationError,
            EngineUnavailableError,
        )

        from backend.integration.ai_errors import (
            build_ai_error_response,
        )

        from backend.database.discovery_repository import (
            ConversationChangedError,
        )

        try:
            if mode == "live":
                engine = current_app.config.get(
                    "CONVERSATION_ENGINE_CALLABLE"
                )

                if engine is None:
                    raise EngineUnavailableError(
                        "Conversation engine is not configured."
                    )

                if (
                    current_app.config.get("ENABLE_MEMBER1_ENGINE")
                    and payload.get("external_ai_consent") is not True
                ):
                    return jsonify(error_response(
                        "AI_CONSENT_REQUIRED",
                        "Permission is required before sending conversation data to Google Gemini."
                    )), 403

                result = process_live_chat(
                    conversation_id,
                    message.strip(),
                    current_app.config["DATABASE_PATH"],
                    get_session_owner(),
                    ConversationEngineService(engine=engine),
                )

            else:
                result = process_persistent_chat(
                    conversation_id,
                    message.strip(),
                    current_app.config["DATABASE_PATH"],
                    get_session_owner(),
                )

        except ConversationChangedError:
            return jsonify(error_response(
                "CONVERSATION_CHANGED",
                "Your conversation has changed. Please try again."
            )), 409

        except IntegrationError as error:
            response, status = build_ai_error_response(error)
            return jsonify(response), status

        except LookupError:
            return jsonify(error_response(
                "NOT_FOUND",
                "Conversation not found."
            )), 404

        return jsonify(success_response(result)), 200

    if mode == "live":
        if current_app.config.get(
            "CONVERSATION_ENGINE_CALLABLE"
        ) is None:
            return jsonify(error_response(
                "SERVICE_UNAVAILABLE",
                "Live AI integration is not configured."
            )), 503

        return jsonify(error_response(
            "CONVERSATION_REQUIRED",
            "A saved conversation is required in live mode."
        )), 400

    if not validate_history(history):
        return jsonify(error_response(
            "INVALID_HISTORY",
            "Conversation history contains invalid records."
        )), 400

    result = generate_mock_response(
        message.strip(),
        history
    )

    return jsonify({
        "success": True,
        "data": result,
        "error": None
    }), 200
