"""Persistent live AI conversation integration."""

from backend.database.connection import (
    initialize_database,
    database_session,
)

from backend.database.ownership import get_owned

from backend.database.discovery_repository import (
    require_owner,
    ConversationChangedError,
)

from backend.integration.conversation_validation import (
    validate_conversation_response,
)

from backend.integration.engine_adapter import (
    EngineContractError,
)


def process_live_chat(
    conversation_id,
    message,
    database_path,
    owner_id,
    service,
):
    """Generate and atomically save a validated AI conversation turn."""

    if not isinstance(message, str):
        raise EngineContractError("Message must be text.")

    message = message.strip()

    if not message or len(message) > 4000:
        raise EngineContractError("Invalid message length.")

    initialize_database(database_path)

    conversation = get_owned(
        database_path,
        owner_id,
        conversation_id,
        include_messages=True,
    )

    if conversation is None:
        raise LookupError("Conversation not found.")

    messages = conversation["messages"]

    expected_version = (
        len(messages),
        max((item["id"] for item in messages), default=0),
    )

    history = [
        {
            "role": item["role"],
            "content": item["content"],
        }
        for item in messages[-40:]
    ]

    # Execute AI outside the database write transaction.
    result = service.respond(
        message,
        history=history,
        user_profile={},
    )

    result = validate_conversation_response(result)

    reply = result["reply"]

    with database_session(database_path) as connection:

        connection.execute("BEGIN IMMEDIATE")

        require_owner(
            connection,
            owner_id,
            conversation_id,
        )

        current = connection.execute(
            """
            SELECT COUNT(*) AS message_count,
                   COALESCE(MAX(id), 0) AS latest_id
            FROM messages
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        current_version = (
            current["message_count"],
            current["latest_id"],
        )

        if current_version != expected_version:
            raise ConversationChangedError(
                "Conversation changed during AI execution."
            )

        title = connection.execute(
            "SELECT title FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()["title"]

        first_message = not any(
            item["role"] == "user"
            for item in messages
        )

        if first_message and title == "New conversation":
            title = message[:45]

            if len(message) > 45:
                title += "..."

        connection.executemany(
            """
            INSERT INTO messages
            (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            [
                (conversation_id, "user", message),
                (conversation_id, "assistant", reply),
            ],
        )

        connection.execute(
            """
            UPDATE conversations
            SET title = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (title, conversation_id),
        )

    result["conversation_id"] = conversation_id
    result["persistent"] = True
    result["mode"] = "live"

    return result
