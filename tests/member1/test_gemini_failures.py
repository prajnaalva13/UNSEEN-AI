from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from google.genai import errors
from conversation_engine import (
    ConversationEngine,
    ConversationService
)


def create_test_engine(monkeypatch):

    monkeypatch.setattr(
        "conversation_engine.engine.dotenv_values",
        lambda path: {
            "GEMINI_API_KEY": "synthetic-test-key",
            "GEMINI_MODEL": "gemini-3.5-flash-lite"
        }
    )

    client = Mock()

    monkeypatch.setattr(
        "conversation_engine.engine.genai.Client",
        lambda **kwargs: client
    )

    monkeypatch.setattr(
        "conversation_engine.engine.time.sleep",
        lambda seconds: None
    )

    engine = ConversationEngine(mode="gemini")

    return engine, client.models.generate_content


def api_error(code):

    return errors.APIError(
        code,
        {
            "error": {
                "code": code,
                "message": "Simulated API error",
                "status": "TEST_ERROR"
            }
        }
    )


def test_successful_gemini_response(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.return_value = SimpleNamespace(
        text="What would you enjoy creating?"
    )

    reply = engine.respond("I enjoy coding.")

    assert reply == "What would you enjoy creating?"
    assert len(engine.get_history()) == 2
    assert generate.call_count == 1


@pytest.mark.parametrize("code", [
    429, 500, 502, 503, 504
])
def test_temporary_failure_recovery(monkeypatch, code):

    engine, generate = create_test_engine(monkeypatch)

    generate.side_effect = [
        api_error(code),
        SimpleNamespace(text="Recovered successfully.")
    ]

    reply = engine.respond("I enjoy drawing.")

    assert reply == "Recovered successfully."
    assert generate.call_count == 2
    assert len(engine.get_history()) == 2


def test_retry_limit(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.side_effect = api_error(503)

    with pytest.raises(RuntimeError):
        engine.respond("Hello")

    assert generate.call_count == 3
    assert engine.get_history() == []


@pytest.mark.parametrize("code", [
    400, 401, 403, 404
])
def test_non_retryable_errors(monkeypatch, code):

    engine, generate = create_test_engine(monkeypatch)

    generate.side_effect = api_error(code)

    with pytest.raises(RuntimeError):
        engine.respond("Hello")

    assert generate.call_count == 1
    assert engine.get_history() == []


def test_empty_gemini_response(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.return_value = SimpleNamespace(text="")

    with pytest.raises(RuntimeError):
        engine.respond("Hello")

    assert engine.get_history() == []


def test_failed_request_preserves_history(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.return_value = SimpleNamespace(
        text="Tell me more about your interests."
    )

    engine.respond("I enjoy coding.")

    original = engine.get_history()

    generate.side_effect = api_error(503)

    with pytest.raises(RuntimeError):
        engine.respond("I also enjoy drawing.")

    assert engine.get_history() == original


def test_service_api_failure(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.side_effect = api_error(503)

    service = ConversationService(mode="gemini")

    result = service.chat("Hello", history=[])

    assert result["success"] is False
    assert result["reply"] is None
    assert result["error"]["code"] == "AI_SERVICE_ERROR"


def test_missing_api_key(monkeypatch):

    monkeypatch.setattr(
        "conversation_engine.engine.dotenv_values",
        lambda path: {}
    )

    with pytest.raises(ValueError):
        ConversationEngine(mode="gemini")


def test_gemini_context_transfer(monkeypatch):

    engine, generate = create_test_engine(monkeypatch)

    generate.return_value = SimpleNamespace(
        text="Tell me more."
    )

    engine.respond("I enjoy drawing.")
    engine.respond("I also enjoy coding.")

    arguments = generate.call_args.kwargs

    assert len(arguments["contents"]) == 3

    prompt = arguments["config"].system_instruction

    assert "creativity" in prompt
    assert "technology" in prompt
    assert "Creative technology and digital design" in prompt
