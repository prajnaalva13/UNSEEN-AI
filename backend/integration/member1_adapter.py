"""Compatibility adapter for Member 1's conversation engine."""

from conversation_engine import ConversationService

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
)

from backend.integration.conversation_service import (
    prepare_conversation_payload,
)

from backend.integration.conversation_validation import (
    validate_conversation_response,
    validate_text_list,
)


def create_conversation_adapter(mode="gemini", service=None):
    """Translate Member 1 responses into the web application contract."""

    if mode not in ("mock", "gemini"):
        raise ValueError("Unsupported conversation mode.")

    if service is None:
        service = ConversationService(
            mode=mode,
            max_messages=20,
        )

    def respond(payload):
        if not isinstance(payload, dict):
            raise EngineContractError("Invalid conversation payload.")

        prepared = prepare_conversation_payload(
            payload.get("message"),
            payload.get("history"),
            payload.get("user_profile"),
        )

        history = prepared["history"]

        if len(history) % 2:
            raise EngineContractError("Incomplete conversation history.")

        for index, item in enumerate(history):
            expected = "user" if index % 2 == 0 else "assistant"

            if item["role"] != expected:
                raise EngineContractError("Invalid conversation sequence.")

        result = service.chat(
            prepared["message"],
            history=history,
        )

        if not isinstance(result, dict):
            raise EngineContractError("Invalid engine response.")

        if result.get("success") is not True:
            raise EngineExecutionError(
                "The conversation engine could not generate a response."
            )

        if result.get("mode") != mode:
            raise EngineContractError("Unexpected conversation mode.")

        profile = result.get("profile")

        if not isinstance(profile, dict):
            raise EngineContractError("Invalid conversation profile.")

        interests = validate_text_list(
            profile.get("interest_signals"),
            "interest_signals",
        )

        user_count = profile.get("user_message_count")

        if type(user_count) is not int or user_count < 1:
            raise EngineContractError("Invalid user message count.")

        response = {
            "reply": result.get("reply"),
            "follow_up_questions": [],
            "extracted_interests": interests,
            "extracted_strengths": [],
            "discovery_ready": (
                len(interests) >= 2 and user_count >= 3
            ),
        }

        return validate_conversation_response(response)

    return respond
