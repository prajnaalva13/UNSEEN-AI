from backend.integration.contracts import (
    success_response,
    error_response,
)


def test_success_response():
    result = success_response({"message": "Hello"})
    assert result["success"] is True
    assert result["data"]["message"] == "Hello"
    assert result["error"] is None


def test_error_response():
    result = error_response("INVALID_INPUT", "Message required")
    assert result["success"] is False
    assert result["data"] is None
    assert result["error"]["code"] == "INVALID_INPUT"
    assert result["error"]["message"] == "Message required"


def test_empty_success_response():
    result = success_response()
    assert result["success"] is True
    assert result["data"] is None
