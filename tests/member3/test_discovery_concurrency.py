import pytest

from app import create_app

from backend.database.connection import initialize_database

from backend.database.ownership import create_owned

from backend.database.repository import add_message

from backend.database.discovery_repository import (
    ConversationChangedError,
    get_discovery,
    save_discovery,
)

from backend.integration.discovery_service import (
    DiscoveryEngineService,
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

    cid = create_owned(path, owner)["id"]

    add_message(
        cid,
        "user",
        "I enjoy programming.",
        path,
    )

    return path, owner, cid


def example_engine(payload):
    return get_discovery_preview()


def test_unchanged_history_allows_save(context):
    service = DiscoveryEngineService(
        engine=example_engine
    )

    result = generate_persistent_discovery(
        *context,
        service,
    )

    assert result["conversation_id"] == context[2]


def test_new_message_prevents_outdated_save(context):
    path, owner, cid = context

    def changing_engine(payload):
        add_message(
            cid,
            "user",
            "I also enjoy design.",
            path,
        )

        return get_discovery_preview()

    service = DiscoveryEngineService(
        engine=changing_engine
    )

    with pytest.raises(ConversationChangedError):
        generate_persistent_discovery(
            *context,
            service,
        )

    assert get_discovery(*context) is None


def test_retry_after_history_change(context):
    path, owner, cid = context

    def changing_engine(payload):
        add_message(
            cid,
            "user",
            "I enjoy technology.",
            path,
        )

        return get_discovery_preview()

    with pytest.raises(ConversationChangedError):
        generate_persistent_discovery(
            *context,
            DiscoveryEngineService(
                engine=changing_engine
            ),
        )

    result = generate_persistent_discovery(
        *context,
        DiscoveryEngineService(
            engine=example_engine
        ),
    )

    assert result is not None


def test_other_conversation_does_not_block_save(context):
    path, owner, cid = context

    another = create_owned(path, owner)["id"]

    def changing_engine(payload):
        add_message(
            another,
            "user",
            "I enjoy music.",
            path,
        )

        return get_discovery_preview()

    result = generate_persistent_discovery(
        *context,
        DiscoveryEngineService(
            engine=changing_engine
        ),
    )

    assert result["conversation_id"] == cid


def test_stale_version_rejected(context):
    with pytest.raises(ConversationChangedError):
        save_discovery(
            *context,
            get_discovery_preview(),
            expected_history_version=(0, 0),
        )

    assert get_discovery(*context) is None


def test_existing_storage_remains_compatible(context):
    revision = save_discovery(
        *context,
        get_discovery_preview(),
    )

    assert get_discovery(*context)["revision"] == revision


def test_existing_discovery_preserved(context):
    revision = save_discovery(
        *context,
        get_discovery_preview(),
    )

    with pytest.raises(ConversationChangedError):
        save_discovery(
            *context,
            get_discovery_preview(),
            expected_history_version=(0, 0),
        )

    assert get_discovery(*context)["revision"] == revision


def test_api_returns_conflict(tmp_path):
    path = tmp_path / "api.db"

    initialize_database(path)

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_PATH": str(path),
        "APP_MODE": "live",
    })

    client = application.test_client()

    response = client.post(
        "/api/conversations",
        json={},
    )

    assert response.status_code == 201

    cid = response.get_json()["data"]["id"]

    add_message(
        cid,
        "user",
        "I enjoy programming.",
        path,
    )

    def changing_engine(payload):
        add_message(
            cid,
            "user",
            "I also enjoy art.",
            path,
        )

        result = get_discovery_preview()
        result["mode"] = "test"
        result["is_personalized"] = True

        return result

    application.config[
        "DISCOVERY_ENGINE_CALLABLE"
    ] = changing_engine

    response = client.post(
        f"/api/discoveries/{cid}/generate",
        json={},
    )

    assert response.status_code == 409

    assert response.get_json()["error"]["code"] == (
        "CONVERSATION_CHANGED"
    )

    assert client.get(
        f"/api/discoveries/{cid}"
    ).status_code == 404
