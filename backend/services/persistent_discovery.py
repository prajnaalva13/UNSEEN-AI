from backend.database.connection import initialize_database

from backend.database.ownership import get_owned

from backend.database.discovery_repository import (
    save_discovery,
    get_discovery,
)

from backend.integration.discovery_validation import (
    validate_discovery_response,
)

from backend.integration.engine_adapter import EngineContractError


def generate_persistent_discovery(
    path,
    owner_id,
    conversation_id,
    service,
    *,
    interests=None,
    strengths=None,
    user_profile=None,
):
    """Generate and save a new conversation-specific discovery."""

    initialize_database(path)

    conversation = get_owned(
        path,
        owner_id,
        conversation_id,
        include_messages=True,
    )

    if conversation is None:
        raise LookupError("Conversation not found.")

    existing = get_discovery(
        path,
        owner_id,
        conversation_id,
    )

    if existing is not None:
        raise FileExistsError(
            "Discovery already exists."
        )

    messages = conversation["messages"]

    history_version = (
        len(messages),
        max((item["id"] for item in messages), default=0),
    )

    history = [
        {
            "role": item["role"],
            "content": item["content"],
        }
        for item in conversation["messages"][-100:]
    ]

    if not any(
        item["role"] == "user"
        for item in history
    ):
        raise EngineContractError(
            "Discovery requires user conversation input."
        )

    result = service.discover(
        history,
        interests=interests,
        strengths=strengths,
        user_profile=user_profile,
    )

    result = validate_discovery_response(result)

    save_discovery(
        path,
        owner_id,
        conversation_id,
        result,
        create_only=True,
        expected_history_version=history_version,
    )

    stored = get_discovery(
        path,
        owner_id,
        conversation_id,
    )

    if stored is None:
        raise LookupError(
            "Discovery result not found."
        )

    return stored
