from copy import deepcopy

from backend.integration.engine_adapter import (
    load_engine,
    execute_engine,
    EngineContractError,
)

from backend.integration.conversation_validation import (
    validate_conversation_response,
)


def prepare_conversation_payload(
    message,
    history=None,
    user_profile=None,
):
    """Prepare input using the proposed conversation contract."""

    if not isinstance(message, str):
        raise EngineContractError("Message must be text.")

    message = message.strip()

    if not message or len(message) > 4000:
        raise EngineContractError("Invalid message length.")

    if history is None:
        history = []

    if user_profile is None:
        user_profile = {}

    if not isinstance(history, list):
        raise EngineContractError("History must be a list.")

    if len(history) > 100:
        raise EngineContractError("History is too large.")

    normalized_history = []

    for item in history:
        if not isinstance(item, dict):
            raise EngineContractError("Invalid history record.")

        role = item.get("role")
        content = item.get("content")

        if role not in ("user", "assistant"):
            raise EngineContractError("Invalid history role.")

        if not isinstance(content, str) or not content.strip():
            raise EngineContractError("Invalid history content.")

        limit = 4000 if role == "user" else 50000

        if len(content) > limit:
            raise EngineContractError("History content is too long.")

        normalized_history.append({
            "role": role,
            "content": content.strip(),
        })

    if not isinstance(user_profile, dict):
        raise EngineContractError("User profile must be a dictionary.")

    return {
        "message": message,
        "history": normalized_history,
        "user_profile": deepcopy(user_profile),
    }


class ConversationEngineService:
    """Execute a configured synchronous conversation engine."""

    def __init__(
        self,
        module_name=None,
        function_name=None,
        engine=None,
    ):
        if engine is None:
            if not module_name or not function_name:
                raise EngineContractError(
                    "Conversation engine configuration is missing."
                )

            engine = load_engine(module_name, function_name)

        if not callable(engine):
            raise EngineContractError(
                "Conversation engine must be callable."
            )

        self.engine = engine

    def respond(
        self,
        message,
        history=None,
        user_profile=None,
    ):
        payload = prepare_conversation_payload(
            message,
            history,
            user_profile,
        )

        result = execute_engine(self.engine, payload)

        return validate_conversation_response(result)
