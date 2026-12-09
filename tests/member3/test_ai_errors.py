import pytest

from backend.integration.ai_errors import (
    classify_ai_error,
    build_ai_error_response,
)

from backend.integration.engine_adapter import (
    EngineUnavailableError,
    EngineExecutionError,
    EngineContractError,
)


@pytest.mark.parametrize(
    "error,code,status,retryable",
    [
        (
            EngineUnavailableError("Private details"),
            "AI_UNAVAILABLE",
            503,
            True,
        ),
        (
            EngineExecutionError("Private details"),
            "AI_EXECUTION_FAILED",
            502,
            True,
        ),
        (
            EngineContractError("Private details"),
            "AI_INVALID_RESPONSE",
            502,
            False,
        ),
        (
            RuntimeError("Private details"),
            "AI_INTERNAL_ERROR",
            500,
            False,
        ),
    ],
)
def test_error_classification(
    error, code, status, retryable
):
    result = classify_ai_error(error)

    assert result["code"] == code
    assert result["status"] == status
    assert result["retryable"] is retryable


@pytest.mark.parametrize("error", [
    EngineUnavailableError("secret-api-key"),
    EngineExecutionError("secret-api-key"),
    EngineContractError("secret-api-key"),
    RuntimeError("secret-api-key"),
])
def test_sensitive_details_not_exposed(error):
    result = classify_ai_error(error)

    assert "secret-api-key" not in str(result)


@pytest.mark.parametrize("error,status", [
    (EngineUnavailableError("Missing engine"), 503),
    (EngineExecutionError("Engine failure"), 502),
    (EngineContractError("Invalid output"), 502),
    (RuntimeError("Unexpected failure"), 500),
])
def test_standard_error_response(error, status):
    response, http_status = build_ai_error_response(error)

    assert response["success"] is False
    assert response["data"] is None
    assert http_status == status
    assert "code" in response["error"]
    assert "message" in response["error"]
    assert "retryable" in response["error"]


def test_response_does_not_contain_traceback():
    response, _ = build_ai_error_response(
        RuntimeError("Traceback: internal file path")
    )

    assert "Traceback" not in str(response)
    assert "internal file path" not in str(response)


def test_response_is_independent():
    error = EngineUnavailableError("Unavailable")

    first = classify_ai_error(error)
    first["message"] = "Modified"

    second = classify_ai_error(error)

    assert second["message"] != "Modified"


def test_no_fake_successful_result():
    response, _ = build_ai_error_response(
        EngineExecutionError("Failure")
    )

    assert response["success"] is False
    assert response["data"] is None
