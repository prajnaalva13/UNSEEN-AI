import sqlite3

import pytest

from backend.database.connection import (
    initialize_database,
    database_session,
)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test.db"

    initialize_database(path)

    return path


def test_database_created(database):
    assert database.exists()


def test_required_tables(database):
    with database_session(database) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()

        names = {row["name"] for row in rows}

        assert "conversations" in names
        assert "messages" in names


def test_foreign_keys_enabled(database):
    with database_session(database) as connection:
        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

        assert result[0] == 1


def test_conversation_insert(database):
    with database_session(database) as connection:
        connection.execute(
            "INSERT INTO conversations (id, title) VALUES (?, ?)",
            ("test-1", "Test conversation")
        )

    with database_session(database) as connection:
        result = connection.execute(
            "SELECT title FROM conversations WHERE id = ?",
            ("test-1",)
        ).fetchone()

        assert result["title"] == "Test conversation"


def test_invalid_message_role(database):
    with database_session(database) as connection:
        connection.execute(
            "INSERT INTO conversations (id) VALUES (?)",
            ("test-1",)
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO messages
                (conversation_id, role, content)
                VALUES (?, ?, ?)
                """,
                ("test-1", "invalid", "Hello")
            )


def test_orphan_message_rejected(database):
    with pytest.raises(sqlite3.IntegrityError):
        with database_session(database) as connection:
            connection.execute(
                """
                INSERT INTO messages
                (conversation_id, role, content)
                VALUES (?, ?, ?)
                """,
                ("missing-id", "user", "Hello")
            )


def test_cascade_delete(database):
    with database_session(database) as connection:
        connection.execute(
            "INSERT INTO conversations (id) VALUES (?)",
            ("test-1",)
        )

        connection.execute(
            """
            INSERT INTO messages
            (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            ("test-1", "user", "Hello")
        )

        connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            ("test-1",)
        )

        count = connection.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

        assert count == 0


def test_transaction_rollback(database):
    with pytest.raises(RuntimeError):
        with database_session(database) as connection:
            connection.execute(
                "INSERT INTO conversations (id) VALUES (?)",
                ("rollback-test",)
            )

            raise RuntimeError("Simulated failure")

    with database_session(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]

        assert count == 0


def test_reinitialization_preserves_data(database):
    with database_session(database) as connection:
        connection.execute(
            "INSERT INTO conversations (id) VALUES (?)",
            ("test-1",)
        )

    initialize_database(database)

    with database_session(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]

        assert count == 1
