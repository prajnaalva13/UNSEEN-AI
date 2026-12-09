import pytest

from backend.services.discovery_preview import get_discovery_preview

from backend.integration.discovery_validation import (
    validate_discovery_response,
    require_text,
    require_text_list,
)

from backend.integration.engine_adapter import EngineContractError


def example_result():
    return get_discovery_preview()


def test_valid_discovery():
    result = validate_discovery_response(example_result())

    assert len(result["hidden_strengths"]) > 0
    assert len(result["opportunities"]) > 0
    assert len(result["action_roadmap"]) > 0


def test_example_not_personalized():
    result = validate_discovery_response(example_result())
    assert result["is_personalized"] is False


@pytest.mark.parametrize("value", [
    None, [], "", 123, True
])
def test_invalid_response(value):
    with pytest.raises(EngineContractError):
        validate_discovery_response(value)


@pytest.mark.parametrize("value", [
    None, "", "   ", 123, [], "a" * 5001
])
def test_invalid_text(value):
    with pytest.raises(EngineContractError):
        require_text(value, "test")


@pytest.mark.parametrize("value", [
    None, "", {}, [], [None], [""]
])
def test_invalid_text_list(value):
    with pytest.raises(EngineContractError):
        require_text_list(value, "test")


@pytest.mark.parametrize("field", [
    "title", "description", "evidence"
])
def test_invalid_strength(field):
    result = example_result()
    result["hidden_strengths"][0][field] = ""

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


@pytest.mark.parametrize("category", [
    "unknown", "", None, 123
])
def test_invalid_category(category):
    result = example_result()
    result["opportunities"][0]["category"] = category

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_category_normalization():
    result = example_result()
    result["opportunities"][0]["category"] = " Career "

    cleaned = validate_discovery_response(result)

    assert cleaned["opportunities"][0]["category"] == "career"


def test_missing_opportunity_reason():
    result = example_result()
    del result["opportunities"][0]["reason"]

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_missing_action_steps():
    result = example_result()
    result["opportunities"][0]["action_steps"] = []

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_invalid_connection():
    result = example_result()
    result["unexpected_connections"][0]["interests"] = [
        "Technology"
    ]

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_duplicate_connection_interests():
    result = example_result()
    result["unexpected_connections"][0]["interests"] = [
        "Technology", "technology"
    ]

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_missing_connection_reason():
    result = example_result()
    del result["unexpected_connections"][0]["reason"]

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_invalid_roadmap_tasks():
    result = example_result()
    result["action_roadmap"][0]["tasks"] = []

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_invalid_roadmap_duration():
    result = example_result()
    result["action_roadmap"][0]["duration"] = ""

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)


def test_duplicate_interests_removed():
    result = example_result()
    result["interests"] = ["Technology", " Technology "]

    cleaned = validate_discovery_response(result)

    assert cleaned["interests"] == ["Technology"]


def test_original_response_unchanged():
    result = example_result()
    result["opportunities"][0]["category"] = " Career "

    validate_discovery_response(result)

    assert result["opportunities"][0]["category"] == " Career "


def test_missing_collection():
    result = example_result()
    del result["opportunities"]

    with pytest.raises(EngineContractError):
        validate_discovery_response(result)
