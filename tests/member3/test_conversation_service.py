import pytest

from backend.integration.conversation_service import (
    ConversationEngineService,
    prepare_conversation_payload,
)

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
    EngineUnavailableError,
)


def example_engine(payload):
    return {
        "reply": "What activities do you enjoy?",
        "follow_up_questions": ["Do you enjoy solving problems?"],
        "extracted_interests": [],
        "extracted_strengths": [],
        "discovery_ready": False,
    }


def test_default_payload():
    assert prepare_conversation_payload("Hello") == {
        "message": "Hello",
        "history": [],
        "user_profile": {},
    }


def test_message_normalization():
    assert prepare_conversation_payload(
        "  Hello  "
    )["message"] == "Hello"


@pytest.mark.parametrize("message", [
    None, 123, "", "   ", "a" * 4001
])
def test_invalid_message(message):
    with pytest.raises(EngineContractError):
        prepare_conversation_payload(message)


@pytest.mark.parametrize("history", [
    "invalid", {}, 123
])
def test_invalid_history(history):
    with pytest.raises(EngineContractError):
        prepare_conversation_payload("Hello", history)


@pytest.mark.parametrize("record", [
    None,
    {},
    {"role": "system", "content": "Hello"},
    {"role": "user", "content": ""},
    {"role": "assistant", "content": 123},
    {"role": "user", "content": "a" * 4001},
])
def test_invalid_history_record(record):
    with pytest.raises(EngineContractError):
        prepare_conversation_payload("Hello", [record])


def test_history_limit():
    history = [
        {"role": "user", "content": "Hello"}
        for _ in range(101)
    ]

    with pytest.raises(EngineContractError):
        prepare_conversation_payload("Hello", history)


def test_history_normalization():
    result = prepare_conversation_payload(
        "Hello",
        [{"role": "user", "content": "  Earlier message  "}]
    )

    assert result["history"][0]["content"] == "Earlier message"


def test_invalid_profile():
    with pytest.raises(EngineContractError):
        prepare_conversation_payload(
            "Hello",
            user_profile=[]
        )


def test_profile_is_copied():
    profile = {"interests": ["Technology"]}

    payload = prepare_conversation_payload(
        "Hello",
        user_profile=profile,
    )

    payload["user_profile"]["interests"].append("Art")

    assert profile["interests"] == ["Technology"]


def test_successful_service_response():
    service = ConversationEngineService(engine=example_engine)

    result = service.respond("Hello")

    assert result["reply"] == "What activities do you enjoy?"


def test_engine_receives_context():
    received = {}

    def engine(payload):
        received.update(payload)
        return example_engine(payload)

    service = ConversationEngineService(engine=engine)

    service.respond(
        "I enjoy coding",
        [{"role": "assistant", "content": "What do you enjoy?"}],
        {"interests": ["Technology"]},
    )

    assert received["message"] == "I enjoy coding"
    assert len(received["history"]) == 1
    assert received["user_profile"]["interests"] == ["Technology"]


def test_invalid_engine_response():
    service = ConversationEngineService(
        engine=lambda payload: {"reply": ""}
    )

    with pytest.raises(EngineContractError):
        service.respond("Hello")


def test_engine_failure():
    def engine(payload):
        raise RuntimeError("Internal failure")

    service = ConversationEngineService(engine=engine)

    with pytest.raises(EngineExecutionError):
        service.respond("Hello")


def test_missing_configuration():
    with pytest.raises(EngineContractError):
        ConversationEngineService()


def test_missing_module():
    with pytest.raises(EngineUnavailableError):
        ConversationEngineService(
            module_name="unseen_missing_test_engine",
            function_name="generate_response",
        )


def test_invalid_callable():
    with pytest.raises(EngineContractError):
        ConversationEngineService(engine=123)


def test_invalid_input_does_not_execute_engine():
    calls = []

    def engine(payload):
        calls.append(payload)
        return example_engine(payload)

    service = ConversationEngineService(engine=engine)

    with pytest.raises(EngineContractError):
        service.respond("")

    assert calls == []
