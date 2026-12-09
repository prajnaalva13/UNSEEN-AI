"""Conversation and message persistence functions."""

from uuid import uuid4

from backend.database.connection import database_session


def validate_title(title):
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Conversation title is required.")

    title = title.strip()

    if len(title) > 100:
        raise ValueError("Title cannot exceed 100 characters.")

    return title


def create_conversation(database_path=None, title="New conversation"):
    title = validate_title(title)
    conversation_id = str(uuid4())

    with database_session(database_path) as connection:
        connection.execute(
            """
            INSERT INTO conversations (id, title)
            VALUES (?, ?)
            """,
            (conversation_id, title)
        )

        row = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        return dict(row)


def list_conversations(database_path=None):
    with database_session(database_path) as connection:
        rows = connection.execute(
            """
            SELECT c.*,
                (
                    SELECT COUNT(*)
                    FROM messages m
                    WHERE m.conversation_id = c.id
                ) AS message_count
            FROM conversations c
            ORDER BY c.updated_at DESC, c.rowid DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_conversation(conversation_id, database_path=None):
    with database_session(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        return dict(row) if row else None


def add_message(
    conversation_id,
    role,
    content,
    database_path=None
):
    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content is required.")

    content = content.strip()

    if role == "user" and len(content) > 4000:
        raise ValueError("User message exceeds 4000 characters.")

    if len(content) > 50000:
        raise ValueError("Message exceeds storage limit.")

    with database_session(database_path) as connection:
        conversation = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        if conversation is None:
            raise LookupError("Conversation not found.")

        cursor = connection.execute(
            """
            INSERT INTO messages
            (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        message_id = cursor.lastrowid

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,)
        )

        if role == "user":
            count = connection.execute(
                """
                SELECT COUNT(*) FROM messages
                WHERE conversation_id = ?
                AND role = 'user'
                """,
                (conversation_id,)
            ).fetchone()[0]

            if count == 1 and conversation["title"] == "New conversation":
                title = content[:45]

                if len(content) > 45:
                    title += "..."

                connection.execute(
                    """
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ?
                    """,
                    (title, conversation_id)
                )

        row = connection.execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,)
        ).fetchone()

        return dict(row)


def get_messages(conversation_id, database_path=None):
    with database_session(database_path) as connection:
        rows = connection.execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def rename_conversation(
    conversation_id,
    title,
    database_path=None
):
    title = validate_title(title)

    with database_session(database_path) as connection:
        cursor = connection.execute(
            """
            UPDATE conversations
            SET title = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (title, conversation_id)
        )

        return cursor.rowcount > 0


def delete_conversation(conversation_id, database_path=None):
    with database_session(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )

        return cursor.rowcount > 0
