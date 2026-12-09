"""Owner-scoped conversation operations."""

from uuid import uuid4

from backend.database.connection import database_session
from backend.database.repository import validate_title


def create_owned(path, owner, title="New conversation"):
    title = validate_title(title)
    cid = str(uuid4())

    with database_session(path) as db:
        db.execute(
            "INSERT INTO conversations (id, title) VALUES (?, ?)",
            (cid, title)
        )

        db.execute(
            """
            INSERT INTO conversation_owners
            (conversation_id, owner_id)
            VALUES (?, ?)
            """,
            (cid, owner)
        )

        row = db.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (cid,)
        ).fetchone()

        return dict(row)


def list_owned(path, owner):
    with database_session(path) as db:
        rows = db.execute(
            """
            SELECT c.*,
                (
                    SELECT COUNT(*) FROM messages m
                    WHERE m.conversation_id = c.id
                ) AS message_count
            FROM conversations c
            JOIN conversation_owners o
                ON o.conversation_id = c.id
            WHERE o.owner_id = ?
            ORDER BY c.updated_at DESC, c.rowid DESC
            """,
            (owner,)
        ).fetchall()

        return [dict(row) for row in rows]


def get_owned(path, owner, cid, include_messages=False):
    with database_session(path) as db:
        db.execute("BEGIN")

        row = db.execute(
            """
            SELECT c.* FROM conversations c
            JOIN conversation_owners o
                ON o.conversation_id = c.id
            WHERE c.id = ? AND o.owner_id = ?
            """,
            (cid, owner)
        ).fetchone()

        if row is None:
            return None

        result = dict(row)

        if include_messages:
            rows = db.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
                """,
                (cid,)
            ).fetchall()

            result["messages"] = [
                dict(item) for item in rows
            ]

        return result


def rename_owned(path, owner, cid, title):
    title = validate_title(title)

    with database_session(path) as db:
        cursor = db.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND EXISTS (
                SELECT 1 FROM conversation_owners
                WHERE conversation_id = conversations.id
                AND owner_id = ?
            )
            """,
            (title, cid, owner)
        )

        return cursor.rowcount > 0


def delete_owned(path, owner, cid):
    with database_session(path) as db:
        cursor = db.execute(
            """
            DELETE FROM conversations
            WHERE id = ?
            AND EXISTS (
                SELECT 1 FROM conversation_owners
                WHERE conversation_id = conversations.id
                AND owner_id = ?
            )
            """,
            (cid, owner)
        )

        return cursor.rowcount > 0
