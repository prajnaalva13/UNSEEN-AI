"""Regression tests for the Member 1 compatibility adapter."""

import pytest
from unittest.mock import Mock

from backend.integration.member1_adapter import (
    create_conversation_adapter,
)

from backend.integration.conversation_service import (
    ConversationEngineService,
)

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
)


def payload(message="I enjoy coding.", history=None):
    return {
        "message": message,
        "history": [] if history is None else history,
        "user_profile": {},
    }


def valid_result():
    return {
        "success": True,
        "mode": "mock",
        "reply": "What would you enjoy building?",
        "profile": {
            "interest_signals": ["technology"],
            "user_message_count": 1,
        },
    }


def fake_adapter(result):
    service = Mock()
    service.chat.return_value = result

    return create_conversation_adapter(
        mode="mock",
        service=service,
    )


def test_actual_engine():
    adapter = create_conversation_adapter(mode="mock")
    result = adapter(payload())

    assert result["reply"]
    assert "technology" in result["extracted_interests"]
    assert result["discovery_ready"] is False


def test_actual_multiturn_conversation():
    service = ConversationEngineService(
        engine=create_conversation_adapter(mode="mock")
    )

    history = []

    for message in [
        "I enjoy drawing and design.",
        "I enjoy coding.",
        "I want to build a technology project.",
    ]:
        result = service.respond(message, history=history)

        history.extend([
            {"role": "user", "content": message},
            {"role": "assistant", "content": result["reply"]},
        ])

    assert result["discovery_ready"] is True
    assert "creativity" in result["extracted_interests"]
    assert "technology" in result["extracted_interests"]
    assert len(history) == 6


def test_no_invented_strengths():
    result = fake_adapter(valid_result())(payload())

    assert result["extracted_strengths"] == []
    assert result["follow_up_questions"] == []


def test_invalid_mode():
    with pytest.raises(ValueError):
        create_conversation_adapter(mode="invalid")


@pytest.mark.parametrize("message", ["", "   ", None, 123, "x" * 4001])
def test_invalid_message(message):
    adapter = create_conversation_adapter(mode="mock")

    with pytest.raises(EngineContractError):
        adapter(payload(message))


def test_incomplete_history():
    adapter = create_conversation_adapter(mode="mock")

    with pytest.raises(EngineContractError):
        adapter(payload(history=[
            {"role": "user", "content": "Hello"}
        ]))


def test_invalid_history_sequence():
    adapter = create_conversation_adapter(mode="mock")

    with pytest.raises(EngineContractError):
        adapter(payload(history=[
            {"role": "assistant", "content": "Hello"},
            {"role": "user", "content": "Hi"},
        ]))


def test_engine_failure():
    adapter = fake_adapter({
        "success": False,
        "error": {"code": "AI_SERVICE_ERROR"},
    })

    with pytest.raises(EngineExecutionError):
        adapter(payload())


def test_invalid_engine_response():
    with pytest.raises(EngineContractError):
        fake_adapter(None)(payload())


def test_unexpected_engine_mode():
    result = valid_result()
    result["mode"] = "gemini"

    with pytest.raises(EngineContractError):
        fake_adapter(result)(payload())


def test_missing_profile():
    result = valid_result()
    result["profile"] = None

    with pytest.raises(EngineContractError):
        fake_adapter(result)(payload())


@pytest.mark.parametrize("reply", ["", "   ", None, 123])
def test_invalid_reply(reply):
    result = valid_result()
    result["reply"] = reply

    with pytest.raises(EngineContractError):
        fake_adapter(result)(payload())


@pytest.mark.parametrize("count", [0, -1, True, "3", None])
def test_invalid_message_count(count):
    result = valid_result()
    result["profile"]["user_message_count"] = count

    with pytest.raises(EngineContractError):
        fake_adapter(result)(payload())


@pytest.mark.parametrize("interests", [None, "coding", [123], [""]])
def test_invalid_interests(interests):
    result = valid_result()
    result["profile"]["interest_signals"] = interests

    with pytest.raises(EngineContractError):
        fake_adapter(result)(payload())


@pytest.mark.parametrize(
    "interests,count,expected",
    [
        (["technology"], 3, False),
        (["technology", "creativity"], 2, False),
        (["technology", "creativity"], 3, True),
        (["technology", "technology"], 3, False),
    ],
)
def test_discovery_readiness(interests, count, expected):
    result = valid_result()
    result["profile"]["interest_signals"] = interests
    result["profile"]["user_message_count"] = count

    response = fake_adapter(result)(payload())

    assert response["discovery_ready"] is expected


def test_history_not_modified():
    history = [
        {"role": "user", "content": "I enjoy drawing."},
        {"role": "assistant", "content": "Tell me more."},
    ]

    original = [item.copy() for item in history]

    adapter = create_conversation_adapter(mode="mock")
    adapter(payload(history=history))

    assert history == original
