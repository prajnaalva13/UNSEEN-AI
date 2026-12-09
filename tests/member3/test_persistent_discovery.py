import pytest

from backend.database.connection import initialize_database

from backend.database.ownership import (
    create_owned,
    delete_owned,
)

from backend.database.repository import add_message

from backend.database.discovery_repository import (
    get_discovery,
)

from backend.integration.discovery_service import (
    DiscoveryEngineService,
)

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)

from backend.services.persistent_discovery import (
    generate_persistent_discovery,
)


@pytest.fixture
def context(tmp_path):
    path = tmp_path / "test.db"

    initialize_database(path)

    owner = "test-owner"

    conversation = create_owned(path, owner)

    cid = conversation["id"]

    add_message(
        cid,
        "user",
        "I enjoy programming.",
        path,
    )

    return path, owner, cid


def example_engine(payload):
    return get_discovery_preview()


def example_service():
    return DiscoveryEngineService(
        engine=example_engine
    )


def test_generate_and_save(context):
    result = generate_persistent_discovery(
        *context,
        example_service(),
    )

    assert result["conversation_id"] == context[2]
    assert len(result["result"]["opportunities"]) > 0
    assert result["completed_tasks"] == []


def test_result_is_persistent(context):
    result = generate_persistent_discovery(
        *context,
        example_service(),
    )

    stored = get_discovery(*context)

    assert stored["revision"] == result["revision"]
    assert stored["result"] == result["result"]


def test_example_remains_non_personalized(context):
    result = generate_persistent_discovery(
        *context,
        example_service(),
    )

    assert result["result"]["is_personalized"] is False


def test_saved_history_reaches_engine(context):
    received = {}

    def engine(payload):
        received.update(payload)
        return get_discovery_preview()

    generate_persistent_discovery(
        *context,
        DiscoveryEngineService(engine=engine),
    )

    assert received["history"][0]["content"] == (
        "I enjoy programming."
    )


def test_context_reaches_engine(context):
    received = {}

    def engine(payload):
        received.update(payload)
        return get_discovery_preview()

    generate_persistent_discovery(
        *context,
        DiscoveryEngineService(engine=engine),
        interests=["Technology"],
        strengths=["Problem solving"],
        user_profile={"goal": "Learning"},
    )

    assert received["interests"] == ["Technology"]
    assert received["strengths"] == ["Problem solving"]
    assert received["user_profile"]["goal"] == "Learning"


def test_unauthorized_owner(context):
    path, owner, cid = context

    with pytest.raises(LookupError):
        generate_persistent_discovery(
            path,
            "another-owner",
            cid,
            example_service(),
        )


def test_unauthorized_request_does_not_execute_engine(context):
    path, owner, cid = context
    calls = []

    def engine(payload):
        calls.append(payload)
        return get_discovery_preview()

    with pytest.raises(LookupError):
        generate_persistent_discovery(
            path,
            "another-owner",
            cid,
            DiscoveryEngineService(engine=engine),
        )

    assert calls == []


def test_missing_conversation(context):
    path, owner, cid = context

    with pytest.raises(LookupError):
        generate_persistent_discovery(
            path,
            owner,
            "missing",
            example_service(),
        )


def test_empty_conversation(context):
    path, owner, cid = context

    empty = create_owned(path, owner)

    with pytest.raises(EngineContractError):
        generate_persistent_discovery(
            path,
            owner,
            empty["id"],
            example_service(),
        )


def test_invalid_response_not_saved(context):
    service = DiscoveryEngineService(
        engine=lambda payload: {}
    )

    with pytest.raises(EngineContractError):
        generate_persistent_discovery(
            *context,
            service,
        )

    assert get_discovery(*context) is None


def test_engine_failure_not_saved(context):
    def engine(payload):
        raise RuntimeError("Engine failure")

    service = DiscoveryEngineService(engine=engine)

    with pytest.raises(EngineExecutionError):
        generate_persistent_discovery(
            *context,
            service,
        )

    assert get_discovery(*context) is None


def test_existing_result_not_overwritten(context):
    original = generate_persistent_discovery(
        *context,
        example_service(),
    )

    with pytest.raises(FileExistsError):
        generate_persistent_discovery(
            *context,
            example_service(),
        )

    stored = get_discovery(*context)

    assert stored["revision"] == original["revision"]


def test_duplicate_request_skips_engine(context):
    generate_persistent_discovery(
        *context,
        example_service(),
    )

    calls = []

    def engine(payload):
        calls.append(payload)
        return get_discovery_preview()

    with pytest.raises(FileExistsError):
        generate_persistent_discovery(
            *context,
            DiscoveryEngineService(engine=engine),
        )

    assert calls == []


def test_conversation_deleted_during_generation(context):
    path, owner, cid = context

    def engine(payload):
        delete_owned(path, owner, cid)
        return get_discovery_preview()

    with pytest.raises(LookupError):
        generate_persistent_discovery(
            *context,
            DiscoveryEngineService(engine=engine),
        )


def test_separate_conversations(context):
    path, owner, cid = context

    another = create_owned(path, owner)

    add_message(
        another["id"],
        "user",
        "I enjoy art.",
        path,
    )

    first = generate_persistent_discovery(
        *context,
        example_service(),
    )

    second = generate_persistent_discovery(
        path,
        owner,
        another["id"],
        example_service(),
    )

    assert first["revision"] != second["revision"]
    assert first["conversation_id"] != second["conversation_id"]
