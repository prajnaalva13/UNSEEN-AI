import pytest

from backend.database.connection import initialize_database

from backend.database.repository import (
    create_conversation,
    list_conversations,
    get_conversation,
    add_message,
    get_messages,
    rename_conversation,
    delete_conversation,
)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "repository_test.db"
    initialize_database(path)
    return path


def test_create_conversation(database):
    result = create_conversation(database)

    assert result["id"]
    assert result["title"] == "New conversation"


def test_unique_conversation_ids(database):
    first = create_conversation(database)
    second = create_conversation(database)

    assert first["id"] != second["id"]


def test_list_conversations(database):
    create_conversation(database)
    create_conversation(database)

    assert len(list_conversations(database)) == 2


def test_get_conversation(database):
    conversation = create_conversation(database)

    result = get_conversation(conversation["id"], database)

    assert result["id"] == conversation["id"]


def test_missing_conversation(database):
    assert get_conversation("missing", database) is None


def test_add_user_message(database):
    conversation = create_conversation(database)

    result = add_message(
        conversation["id"],
        "user",
        "Hello",
        database
    )

    assert result["content"] == "Hello"
    assert result["role"] == "user"


def test_add_assistant_message(database):
    conversation = create_conversation(database)

    result = add_message(
        conversation["id"],
        "assistant",
        "Welcome to UNSEEN AI",
        database
    )

    assert result["role"] == "assistant"


def test_message_order(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    add_message(cid, "user", "Hello", database)
    add_message(cid, "assistant", "Welcome", database)

    messages = get_messages(cid, database)

    assert len(messages) == 2
    assert messages[0]["content"] == "Hello"
    assert messages[1]["content"] == "Welcome"


def test_automatic_title(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    add_message(cid, "user", "Discover my strengths", database)

    result = get_conversation(cid, database)

    assert result["title"] == "Discover my strengths"


def test_rename_conversation(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    assert rename_conversation(cid, "Career exploration", database)

    result = get_conversation(cid, database)

    assert result["title"] == "Career exploration"


def test_delete_conversation(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    assert delete_conversation(cid, database)
    assert get_conversation(cid, database) is None


def test_delete_messages_with_conversation(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    add_message(cid, "user", "Hello", database)
    delete_conversation(cid, database)

    assert get_messages(cid, database) == []


def test_invalid_role(database):
    conversation = create_conversation(database)

    with pytest.raises(ValueError):
        add_message(
            conversation["id"],
            "invalid",
            "Hello",
            database
        )


def test_empty_message(database):
    conversation = create_conversation(database)

    with pytest.raises(ValueError):
        add_message(
            conversation["id"],
            "user",
            " ",
            database
        )


def test_missing_conversation_message(database):
    with pytest.raises(LookupError):
        add_message("missing", "user", "Hello", database)


def test_sql_injection_treated_as_text(database):
    conversation = create_conversation(database)

    content = "Hello'; DROP TABLE conversations; --"

    add_message(
        conversation["id"],
        "user",
        content,
        database
    )

    assert len(list_conversations(database)) == 1

    messages = get_messages(conversation["id"], database)

    assert messages[0]["content"] == content


def test_message_count(database):
    conversation = create_conversation(database)
    cid = conversation["id"]

    add_message(cid, "user", "Hello", database)
    add_message(cid, "assistant", "Welcome", database)

    assert list_conversations(database)[0]["message_count"] == 2


def test_conversation_isolation(database):
    first = create_conversation(database)
    second = create_conversation(database)

    add_message(first["id"], "user", "First", database)
    add_message(second["id"], "user", "Second", database)

    assert get_messages(first["id"], database)[0]["content"] == "First"
    assert get_messages(second["id"], database)[0]["content"] == "Second"


def test_long_user_message(database):
    conversation = create_conversation(database)

    with pytest.raises(ValueError):
        add_message(
            conversation["id"],
            "user",
            "a" * 4001,
            database
        )


def test_invalid_title(database):
    with pytest.raises(ValueError):
        create_conversation(database, title=" ")


def test_missing_conversation_delete(database):
    assert delete_conversation("missing", database) is False
