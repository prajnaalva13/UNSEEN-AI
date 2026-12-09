import pytest

from backend.database.connection import initialize_database

from backend.database.ownership import (
    create_owned,
    get_owned,
    delete_owned,
    rename_owned,
)

from backend.database.repository import add_message

from backend.database.discovery_repository import (
    ConversationChangedError,
)

from backend.integration.conversation_service import (
    ConversationEngineService,
)

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
)

from backend.services.live_chat import process_live_chat


@pytest.fixture
def context(tmp_path):
    path = tmp_path / "test.db"

    initialize_database(path)

    owner = "test-owner"

    cid = create_owned(path, owner)["id"]

    return cid, path, owner


def example_engine(payload):
    return {
        "reply": "What do you enjoy creating?",
        "follow_up_questions": [
            "What do you enjoy creating?"
        ],
        "extracted_interests": ["Technology"],
        "extracted_strengths": [],
        "discovery_ready": False,
    }


def respond(context, message="Hello", engine=example_engine):
    cid, path, owner = context

    return process_live_chat(
        cid,
        message,
        path,
        owner,
        ConversationEngineService(engine=engine),
    )


def saved_messages(context):
    cid, path, owner = context

    return get_owned(
        path,
        owner,
        cid,
        include_messages=True,
    )["messages"]


def test_live_response(context):
    result = respond(context)

    assert result["reply"] == (
        "What do you enjoy creating?"
    )

    assert result["persistent"] is True
    assert result["mode"] == "live"


def test_both_messages_saved(context):
    respond(context)

    messages = saved_messages(context)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_saved_history_reaches_engine(context):
    respond(context, "I enjoy coding.")

    received = {}

    def engine(payload):
        received.update(payload)
        return example_engine(payload)

    respond(context, "I also enjoy design.", engine)

    assert len(received["history"]) == 2
    assert received["history"][0]["content"] == (
        "I enjoy coding."
    )

    assert received["message"] == (
        "I also enjoy design."
    )


def test_first_message_updates_title(context):
    cid, path, owner = context

    respond(context, "Exploring my interests")

    conversation = get_owned(path, owner, cid)

    assert conversation["title"] == (
        "Exploring my interests"
    )


def test_custom_title_preserved(context):
    cid, path, owner = context

    rename_owned(path, owner, cid, "My journey")

    respond(context)

    assert get_owned(path, owner, cid)["title"] == (
        "My journey"
    )


def test_title_truncated(context):
    cid, path, owner = context

    respond(context, "A" * 100)

    assert get_owned(path, owner, cid)["title"] == (
        "A" * 45 + "..."
    )


def test_unauthorized_owner(context):
    cid, path, owner = context

    calls = []

    def engine(payload):
        calls.append(payload)
        return example_engine(payload)

    with pytest.raises(LookupError):
        process_live_chat(
            cid,
            "Hello",
            path,
            "another-owner",
            ConversationEngineService(engine=engine),
        )

    assert calls == []
    assert saved_messages(context) == []


def test_missing_conversation(context):
    cid, path, owner = context

    with pytest.raises(LookupError):
        process_live_chat(
            "missing",
            "Hello",
            path,
            owner,
            ConversationEngineService(
                engine=example_engine
            ),
        )


@pytest.mark.parametrize(
    "message",
    [None, 123, "", "   ", "A" * 4001],
)
def test_invalid_message(context, message):

    with pytest.raises(EngineContractError):
        respond(context, message)

    assert saved_messages(context) == []


def test_invalid_engine_response(context):

    with pytest.raises(EngineContractError):
        respond(
            context,
            engine=lambda payload: {},
        )

    assert saved_messages(context) == []


def test_engine_failure_saves_nothing(context):

    def engine(payload):
        raise RuntimeError("Private engine failure")

    with pytest.raises(EngineExecutionError):
        respond(context, engine=engine)

    assert saved_messages(context) == []


def test_existing_history_preserved_on_failure(context):
    respond(context)

    before = saved_messages(context)

    def engine(payload):
        raise RuntimeError("Engine failure")

    with pytest.raises(EngineExecutionError):
        respond(context, engine=engine)

    assert saved_messages(context) == before


def test_concurrent_message_rejected(context):
    cid, path, owner = context

    def engine(payload):

        add_message(
            cid,
            "user",
            "Another browser message",
            path,
        )

        return example_engine(payload)

    with pytest.raises(ConversationChangedError):
        respond(context, engine=engine)

    messages = saved_messages(context)

    assert len(messages) == 1

    assert messages[0]["content"] == (
        "Another browser message"
    )


def test_deleted_conversation_rejected(context):
    cid, path, owner = context

    def engine(payload):
        delete_owned(path, owner, cid)
        return example_engine(payload)

    with pytest.raises(LookupError):
        respond(context, engine=engine)

    assert get_owned(path, owner, cid) is None


def test_other_conversation_does_not_block(context):
    cid, path, owner = context

    another = create_owned(path, owner)["id"]

    def engine(payload):
        add_message(
            another,
            "user",
            "Another conversation",
            path,
        )

        return example_engine(payload)

    result = respond(context, engine=engine)

    assert result["conversation_id"] == cid


def test_recent_history_limit(context):
    cid, path, owner = context

    for index in range(45):
        add_message(
            cid,
            "user",
            f"Message {index}",
            path,
        )

    received = {}

    def engine(payload):
        received.update(payload)
        return example_engine(payload)

    respond(context, engine=engine)

    assert len(received["history"]) == 40

    assert received["history"][0]["content"] == (
        "Message 5"
    )


def test_discovery_readiness_preserved(context):

    def engine(payload):
        result = example_engine(payload)
        result["discovery_ready"] = True
        return result

    result = respond(context, engine=engine)

    assert result["discovery_ready"] is True


def test_extracted_interests_preserved(context):
    result = respond(context)

    assert result["extracted_interests"] == [
        "Technology"
    ]


def test_concurrent_title_change_preserved(context):
    cid, path, owner = context

    def engine(payload):
        rename_owned(
            path,
            owner,
            cid,
            "Updated title",
        )

        return example_engine(payload)

    respond(context, engine=engine)

    assert get_owned(path, owner, cid)["title"] == (
        "Updated title"
    )
