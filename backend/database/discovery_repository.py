"""Private, conversation-specific discovery storage."""

import json
from uuid import uuid4

from backend.database.connection import (
    database_session,
    initialize_database,
)

from backend.database.discovery_validation import (
    validate_discovery_result,
)


def require_owner(connection, owner_id, conversation_id):

    row = connection.execute(
        """
        SELECT c.id
        FROM conversations c
        JOIN conversation_owners o
          ON o.conversation_id = c.id
        WHERE c.id = ?
          AND o.owner_id = ?
        """,
        (conversation_id, owner_id),
    ).fetchone()

    if row is None:
        raise LookupError("Conversation not found.")


class ConversationChangedError(RuntimeError):
    pass


def save_discovery(
    path,
    owner_id,
    conversation_id,
    result,
    *,
    create_only=False,
    expected_history_version=None,
):

    encoded = validate_discovery_result(result)

    initialize_database(path)

    revision = str(uuid4())

    with database_session(path) as connection:

        connection.execute("BEGIN IMMEDIATE")

        require_owner(connection, owner_id, conversation_id)

        if expected_history_version is not None:
            current = connection.execute(
                '''
                SELECT COUNT(*) AS message_count,
                       COALESCE(MAX(id), 0) AS latest_id
                FROM messages
                WHERE conversation_id = ?
                ''',
                (conversation_id,),
            ).fetchone()

            current_version = (
                current["message_count"],
                current["latest_id"],
            )

            if current_version != expected_history_version:
                raise ConversationChangedError(
                    "Conversation changed during generation."
                )

        if create_only:

            existing = connection.execute(
                "SELECT 1 FROM discovery_results WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()

            if existing is not None:
                raise FileExistsError("Discovery already exists.")

        connection.execute(
            """
            INSERT INTO discovery_results (
                conversation_id,
                result_json,
                revision
            )
            VALUES (?, ?, ?)
            ON CONFLICT(conversation_id)
            DO UPDATE SET
                result_json = excluded.result_json,
                revision = excluded.revision,
                updated_at = CURRENT_TIMESTAMP
            """,
            (conversation_id, encoded, revision),
        )

        connection.execute(
            """
            DELETE FROM roadmap_progress
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        )

    return revision


def get_discovery(path, owner_id, conversation_id):

    initialize_database(path)

    with database_session(path) as connection:

        connection.execute("BEGIN")

        require_owner(connection, owner_id, conversation_id)

        row = connection.execute(
            """
            SELECT *
            FROM discovery_results
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            return None

        progress = connection.execute(
            """
            SELECT stage_id, task_index, completed_at
            FROM roadmap_progress
            WHERE conversation_id = ?
            ORDER BY stage_id, task_index
            """,
            (conversation_id,),
        ).fetchall()

        return {
            "conversation_id": conversation_id,
            "revision": row["revision"],
            "result": json.loads(row["result_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "completed_tasks": [
                dict(item) for item in progress
            ],
        }


def set_task_progress(
    path,
    owner_id,
    conversation_id,
    revision,
    stage_id,
    task_index,
    completed,
):

    if type(completed) is not bool:
        raise ValueError("Completion status must be boolean.")

    if type(task_index) is not int or task_index < 0:
        raise ValueError("Invalid task index.")

    if not isinstance(stage_id, str) or not stage_id:
        raise ValueError("Invalid stage ID.")

    initialize_database(path)

    with database_session(path) as connection:

        connection.execute("BEGIN IMMEDIATE")

        require_owner(connection, owner_id, conversation_id)

        row = connection.execute(
            """
            SELECT result_json, revision
            FROM discovery_results
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            raise LookupError("Discovery result not found.")

        if row["revision"] != revision:
            raise ValueError("Discovery result has changed.")

        result = json.loads(row["result_json"])

        stage = next(
            (
                item
                for item in result["action_roadmap"]
                if item["id"] == stage_id
            ),
            None,
        )

        if stage is None or task_index >= len(stage["tasks"]):
            raise ValueError("Roadmap task not found.")

        if completed:

            connection.execute(
                """
                INSERT OR IGNORE INTO roadmap_progress (
                    conversation_id,
                    stage_id,
                    task_index
                )
                VALUES (?, ?, ?)
                """,
                (conversation_id, stage_id, task_index),
            )

        else:

            connection.execute(
                """
                DELETE FROM roadmap_progress
                WHERE conversation_id = ?
                  AND stage_id = ?
                  AND task_index = ?
                """,
                (conversation_id, stage_id, task_index),
            )

    return completed


def reset_task_progress(
    path,
    owner_id,
    conversation_id,
    revision,
):

    initialize_database(path)

    with database_session(path) as connection:

        connection.execute("BEGIN IMMEDIATE")

        require_owner(connection, owner_id, conversation_id)

        row = connection.execute(
            """
            SELECT revision
            FROM discovery_results
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            raise LookupError("Discovery result not found.")

        if row["revision"] != revision:
            raise ValueError("Discovery result has changed.")

        connection.execute(
            """
            DELETE FROM roadmap_progress
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        )
