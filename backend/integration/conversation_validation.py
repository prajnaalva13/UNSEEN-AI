from backend.integration.engine_adapter import EngineContractError


def validate_text_list(value, field, maximum=100, text_limit=1000):
    if not isinstance(value, list):
        raise EngineContractError(f"{field} must be a list.")

    if len(value) > maximum:
        raise EngineContractError(f"{field} contains too many items.")

    cleaned = []

    for item in value:
        if not isinstance(item, str):
            raise EngineContractError(f"{field} contains invalid text.")

        item = item.strip()

        if not item or len(item) > text_limit:
            raise EngineContractError(f"{field} contains invalid text.")

        if item not in cleaned:
            cleaned.append(item)

    return cleaned


def validate_conversation_response(result):
    """Validate and normalize a proposed conversation response."""

    if not isinstance(result, dict):
        raise EngineContractError("Conversation response must be a dictionary.")

    reply = result.get("reply")

    if not isinstance(reply, str):
        raise EngineContractError("Conversation reply must be text.")

    reply = reply.strip()

    if not reply or len(reply) > 50000:
        raise EngineContractError("Conversation reply is invalid.")

    discovery_ready = result.get("discovery_ready")

    if type(discovery_ready) is not bool:
        raise EngineContractError("Discovery readiness must be boolean.")

    return {
        "reply": reply,
        "follow_up_questions": validate_text_list(
            result.get("follow_up_questions"),
            "follow_up_questions",
            maximum=10,
        ),
        "extracted_interests": validate_text_list(
            result.get("extracted_interests"),
            "extracted_interests",
        ),
        "extracted_strengths": validate_text_list(
            result.get("extracted_strengths"),
            "extracted_strengths",
        ),
        "discovery_ready": discovery_ready,
    }
