from backend.integration.engine_adapter import (
    EngineUnavailableError,
    EngineExecutionError,
    EngineContractError,
)


def classify_ai_error(error):
    """Convert internal AI errors into safe public responses."""

    if isinstance(error, EngineUnavailableError):
        return {
            "code": "AI_UNAVAILABLE",
            "message": (
                "The AI service is temporarily unavailable. "
                "Please try again later."
            ),
            "status": 503,
            "retryable": True,
        }

    if isinstance(error, EngineExecutionError):
        return {
            "code": "AI_EXECUTION_FAILED",
            "message": (
                "Unable to complete your AI request. "
                "Please try again."
            ),
            "status": 502,
            "retryable": True,
        }

    if isinstance(error, EngineContractError):
        return {
            "code": "AI_INVALID_RESPONSE",
            "message": (
                "Unable to process the AI request or response. "
                "Please try again."
            ),
            "status": 502,
            "retryable": False,
        }

    return {
        "code": "AI_INTERNAL_ERROR",
        "message": (
            "Something went wrong. Please try again later."
        ),
        "status": 500,
        "retryable": False,
    }


def build_ai_error_response(error):
    """Return a standardized response and HTTP status."""

    details = classify_ai_error(error)

    return {
        "success": False,
        "data": None,
        "error": {
            "code": details["code"],
            "message": details["message"],
            "retryable": details["retryable"],
        },
    }, details["status"]
