import pytest

from backend.services.mock_conversation import generate_mock_response


@pytest.mark.parametrize("message", [
    "Hello",
    "Discover my hidden strengths",
    "Explore new career paths",
    "Connect my interests",
    "Find a unique project idea",
    "I enjoy learning new things",
])
def test_mock_response(message):
    result = generate_mock_response(message)

    assert isinstance(result["reply"], str)
    assert result["reply"]
    assert result["mode"] == "mock"
    assert result["discovery_ready"] is False
    assert isinstance(result["extracted_interests"], list)
    assert isinstance(result["extracted_strengths"], list)


@pytest.mark.parametrize("message", ["", "   ", None, 123])
def test_invalid_message(message):
    with pytest.raises(ValueError):
        generate_mock_response(message)


def test_context_specific_response():
    strength = generate_mock_response("hidden strengths")
    career = generate_mock_response("career opportunities")

    assert strength["reply"] != career["reply"]


def test_no_false_discovery():
    result = generate_mock_response("I like computers")

    assert result["extracted_strengths"] == []
    assert result["discovery_ready"] is False
