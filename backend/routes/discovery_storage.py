"""Private discovery and roadmap progress endpoints."""

from flask import (
    Blueprint,
    current_app,
    jsonify,
    request,
)

from backend.integration.contracts import (
    success_response,
    error_response,
)

from backend.session_security import get_session_owner

from backend.request_security import valid_conversation_id

from backend.database.discovery_repository import (
    save_discovery,
    get_discovery,
    set_task_progress,
    reset_task_progress,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)


discovery_storage = Blueprint(
    "discovery_storage",
    __name__,
    url_prefix="/api/discoveries",
)


def failure(code, message, status):

    return jsonify(
        error_response(code, message)
    ), status


def not_found():

    return failure(
        "NOT_FOUND",
        "Conversation or discovery result not found.",
        404,
    )


def invalid_request(message):

    return failure(
        "INVALID_REQUEST",
        message,
        400,
    )


def context(conversation_id):

    return (
        current_app.config["DATABASE_PATH"],
        get_session_owner(),
        conversation_id,
    )


def progress_error(error):

    if str(error) == "Discovery result has changed.":

        return failure(
            "STALE_REVISION",
            "Discoveries have changed. Reload before updating progress.",
            409,
        )

    return invalid_request(str(error))


@discovery_storage.get("/<conversation_id>")
def retrieve_discovery(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    try:

        stored = get_discovery(
            *context(conversation_id)
        )

    except LookupError:

        return not_found()

    if stored is None:
        return not_found()

    return jsonify(success_response(stored))


@discovery_storage.post("/<conversation_id>/preview")
def save_preview(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    if current_app.config["APP_MODE"] != "mock":

        return failure(
            "PREVIEW_DISABLED",
            "Example discoveries are disabled.",
            503,
        )

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict) or payload:

        return invalid_request(
            "An empty JSON object is required."
        )

    ctx = context(conversation_id)

    try:

        existing = get_discovery(*ctx)

        if existing is not None:

            return failure(
                "DISCOVERY_EXISTS",
                "Saved discoveries already exist.",
                409,
            )

        result = get_discovery_preview()

        save_discovery(*ctx, result, create_only=True)

        stored = get_discovery(*ctx)

    except FileExistsError:

        return failure(
            "DISCOVERY_EXISTS",
            "Saved discoveries already exist.",
            409,
        )

    except LookupError:

        return not_found()

    if stored is None:
        return not_found()

    return jsonify(success_response(stored)), 201


@discovery_storage.patch("/<conversation_id>/progress")
def update_progress(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    payload = request.get_json(silent=True)

    required = {
        "revision",
        "stage_id",
        "task_index",
        "completed",
    }

    if not isinstance(payload, dict) or set(payload) != required:

        return invalid_request(
            "Revision, stage ID, task index and completion status are required."
        )

    if not valid_conversation_id(payload["revision"]):

        return invalid_request("Invalid discovery revision.")

    if (
        not isinstance(payload["stage_id"], str)
        or not payload["stage_id"].strip()
        or len(payload["stage_id"]) > 100
    ):

        return invalid_request("Invalid stage ID.")

    ctx = context(conversation_id)

    try:

        set_task_progress(
            *ctx,
            payload["revision"],
            payload["stage_id"],
            payload["task_index"],
            payload["completed"],
        )

        stored = get_discovery(*ctx)

    except LookupError:

        return not_found()

    except ValueError as error:

        return progress_error(error)

    if stored is None:
        return not_found()

    return jsonify(success_response(stored))


@discovery_storage.post("/<conversation_id>/progress/reset")
def reset_progress(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict) or set(payload) != {"revision"}:

        return invalid_request("Discovery revision is required.")

    if not valid_conversation_id(payload["revision"]):

        return invalid_request("Invalid discovery revision.")

    ctx = context(conversation_id)

    try:

        reset_task_progress(
            *ctx,
            payload["revision"],
        )

        stored = get_discovery(*ctx)

    except LookupError:

        return not_found()

    except ValueError as error:

        return progress_error(error)

    if stored is None:
        return not_found()

    return jsonify(success_response(stored))


# Personalized discovery generation endpoint

from backend.integration.discovery_service import DiscoveryEngineService

from backend.integration.engine_adapter import (
    IntegrationError,
    EngineUnavailableError,
    EngineContractError,
)

from backend.integration.ai_errors import build_ai_error_response

from backend.services.persistent_discovery import (
    generate_persistent_discovery,
)

from backend.database.ownership import get_owned

from backend.database.discovery_repository import (
    ConversationChangedError,
)


class InsufficientDiscoveryInput(IntegrationError):
    """More conversation evidence is required."""


@discovery_storage.post("/<conversation_id>/generate")
def generate_discovery(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict) or payload:
        return invalid_request(
            "An empty JSON object is required."
        )

    if current_app.config["APP_MODE"] != "live":
        return failure(
            "AI_UNAVAILABLE",
            "Personalized AI discovery is not enabled.",
            503,
        )

    ctx = context(conversation_id)

    try:
        conversation = get_owned(
            *ctx,
            include_messages=True,
        )

        if conversation is None:
            return not_found()

        if not any(
            item["role"] == "user"
            for item in conversation["messages"]
        ):
            return invalid_request(
                "Start a conversation before generating discoveries."
            )

        if get_discovery(*ctx) is not None:
            return failure(
                "DISCOVERY_EXISTS",
                "Saved discoveries already exist.",
                409,
            )

        engine = current_app.config.get(
            "DISCOVERY_ENGINE_CALLABLE"
        )

        if engine is None:
            raise EngineUnavailableError(
                "Discovery engine is not configured."
            )

        service = DiscoveryEngineService(
            engine=engine
        )

        class PersonalizedService:

            def discover(self, *args, **kwargs):

                result = service.discover(
                    *args,
                    **kwargs,
                )

                if result["is_personalized"] is not True:
                    raise EngineContractError(
                        "Personalized result required."
                    )

                if result.get("mode") == "mock":
                    raise EngineContractError(
                        "Mock results are not permitted."
                    )

                if result.get("mode") == "member2_knowledge_matching":
                    if (
                        not result["opportunities"]
                        or not result["hidden_strengths"]
                        or not result["action_roadmap"]
                    ):
                        raise InsufficientDiscoveryInput(
                            "More conversation evidence is required."
                        )

                return result

        stored = generate_persistent_discovery(
            *ctx,
            PersonalizedService(),
        )

        return jsonify(success_response(stored)), 201

    except LookupError:
        return not_found()

    except FileExistsError:
        return failure(
            "DISCOVERY_EXISTS",
            "Saved discoveries already exist.",
            409,
        )

    except ConversationChangedError:
        return failure(
            "CONVERSATION_CHANGED",
            "Your conversation has changed. Please generate discoveries again.",
            409,
        )

    except InsufficientDiscoveryInput:
        return failure(
            "INSUFFICIENT_DISCOVERY_INPUT",
            "We are just getting to know you! Share more about "
            "what you enjoy, what makes you curious, or something "
            "you would love to create. Then try discovering again.",
            400,
        )

    except IntegrationError as error:
        response, status = build_ai_error_response(error)
        return jsonify(response), status


# Local rule-based discovery endpoint

from backend.services.local_discovery import generate_local_discovery


@discovery_storage.post("/<conversation_id>/generate-local")
def generate_local(conversation_id):

    if not valid_conversation_id(conversation_id):
        return invalid_request("Invalid conversation ID.")

    if current_app.config["APP_MODE"] != "mock":
        return failure(
            "LOCAL_DISCOVERY_DISABLED",
            "Local discovery is disabled.",
            503,
        )

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict) or payload:
        return invalid_request("An empty JSON object is required.")

    ctx = context(conversation_id)

    class LocalDiscoveryService:

        def discover(self, history, **kwargs):
            return generate_local_discovery({
                "history": history
            })

    try:
        conversation = get_owned(
            *ctx,
            include_messages=True,
        )

        if conversation is None:
            return not_found()

        if get_discovery(*ctx) is not None:
            return failure(
                "DISCOVERY_EXISTS",
                "Saved discoveries already exist.",
                409,
            )

        stored = generate_persistent_discovery(
            *ctx,
            LocalDiscoveryService(),
        )

        return jsonify(success_response(stored)), 201

    except LookupError:
        return not_found()

    except FileExistsError:
        return failure(
            "DISCOVERY_EXISTS",
            "Saved discoveries already exist.",
            409,
        )

    except ConversationChangedError:
        return failure(
            "CONVERSATION_CHANGED",
            "Your conversation changed. Please try again.",
            409,
        )

    except EngineContractError:
        return failure(
            "INSUFFICIENT_DISCOVERY_INPUT",
            "Share more about your interests before generating discoveries.",
            400,
        )

    except IntegrationError as error:
        response, status = build_ai_error_response(error)
        return jsonify(response), status
