import pytest

from backend.integration.engine_adapter import (
    load_engine,
    execute_engine,
    EngineUnavailableError,
    EngineExecutionError,
    EngineContractError,
)

def test_load_valid_engine():
    engine = load_engine("builtins", "dict")
    assert callable(engine)

def test_missing_module():
    with pytest.raises(EngineUnavailableError):
        load_engine("unseen_missing_test_module", "run")

def test_missing_function():
    with pytest.raises(EngineUnavailableError):
        load_engine("builtins", "unseen_missing_function")

def test_non_callable_attribute():
    with pytest.raises(EngineContractError):
        load_engine("math", "pi")

def test_execute_valid_engine():
    result = execute_engine(
        lambda payload: {"reply": payload["message"]},
        {"message": "Hello"}
    )

    assert result == {"reply": "Hello"}

def test_invalid_engine():
    with pytest.raises(EngineContractError):
        execute_engine(None, {})

@pytest.mark.parametrize("payload", [
    None, [], "hello", 123, True
])
def test_invalid_input(payload):
    with pytest.raises(EngineContractError):
        execute_engine(lambda value: {}, payload)

@pytest.mark.parametrize("result", [
    None, [], "hello", 123, True
])
def test_invalid_output(result):
    with pytest.raises(EngineContractError):
        execute_engine(lambda payload: result, {})

def test_engine_execution_failure():
    def failing_engine(payload):
        raise RuntimeError("Internal failure")

    with pytest.raises(EngineExecutionError):
        execute_engine(failing_engine, {})

def test_error_does_not_expose_internal_details():
    def failing_engine(payload):
        raise RuntimeError("Sensitive internal details")

    with pytest.raises(EngineExecutionError) as error:
        execute_engine(failing_engine, {})

    assert "Sensitive internal details" not in str(error.value)
