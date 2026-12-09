import pytest

from backend.integration.conversation_validation import (
    validate_conversation_response,
)

from backend.integration.engine_adapter import EngineContractError


def valid_response():
    return {
        "reply": "What activities do you enjoy?",
        "follow_up_questions": ["Do you enjoy creating things?"],
        "extracted_interests": ["Technology"],
        "extracted_strengths": ["Problem solving"],
        "discovery_ready": False,
    }


def test_valid_response():
    result = valid_response()
    assert validate_conversation_response(result) == result


def test_reply_whitespace():
    result = valid_response()
    result["reply"] = "  Hello  "
    assert validate_conversation_response(result)["reply"] == "Hello"


def test_duplicate_interests():
    result = valid_response()
    result["extracted_interests"] = ["Technology", " Technology "]

    assert validate_conversation_response(
        result
    )["extracted_interests"] == ["Technology"]


def test_empty_collections():
    result = valid_response()

    for field in (
        "follow_up_questions",
        "extracted_interests",
        "extracted_strengths",
    ):
        result[field] = []

    assert validate_conversation_response(result) == result


@pytest.mark.parametrize("reply", [
    None, "", "   ", 123, [], "a" * 50001
])
def test_invalid_reply(reply):
    result = valid_response()
    result["reply"] = reply

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


@pytest.mark.parametrize("value", [
    None, "true", 1, []
])
def test_invalid_discovery_readiness(value):
    result = valid_response()
    result["discovery_ready"] = value

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


@pytest.mark.parametrize("field", [
    "follow_up_questions",
    "extracted_interests",
    "extracted_strengths",
])
def test_invalid_collection(field):
    result = valid_response()
    result[field] = "Invalid"

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


@pytest.mark.parametrize("item", [
    None, 123, "", "   ", "a" * 1001
])
def test_invalid_collection_item(item):
    result = valid_response()
    result["extracted_interests"] = [item]

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


def test_too_many_questions():
    result = valid_response()
    result["follow_up_questions"] = [
        f"Question {i}" for i in range(11)
    ]

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


def test_missing_field():
    result = valid_response()
    del result["extracted_strengths"]

    with pytest.raises(EngineContractError):
        validate_conversation_response(result)


def test_invalid_response_type():
    with pytest.raises(EngineContractError):
        validate_conversation_response([])


def test_original_response_not_modified():
    result = valid_response()
    result["reply"] = "  Hello  "

    validate_conversation_response(result)

    assert result["reply"] == "  Hello  "
