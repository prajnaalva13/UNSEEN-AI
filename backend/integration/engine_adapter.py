from importlib import import_module

class IntegrationError(RuntimeError):
    """Base integration error."""

class EngineUnavailableError(IntegrationError):
    """Required engine is unavailable."""

class EngineExecutionError(IntegrationError):
    """Engine execution failed."""

class EngineContractError(IntegrationError):
    """Engine input or output is invalid."""

def load_engine(module_name, function_name):
    """Load a configured engine function."""

    try:
        module = import_module(module_name)
        engine = getattr(module, function_name)

    except (ImportError, AttributeError) as exc:
        raise EngineUnavailableError(
            "The configured AI engine is unavailable."
        ) from exc

    if not callable(engine):
        raise EngineContractError(
            "The configured engine must be callable."
        )

    return engine

def execute_engine(engine, payload):
    """Execute an engine using a dictionary contract."""

    if not callable(engine):
        raise EngineContractError(
            "Engine must be callable."
        )

    if not isinstance(payload, dict):
        raise EngineContractError(
            "Engine input must be a dictionary."
        )

    try:
        result = engine(payload)

    except Exception as exc:
        raise EngineExecutionError(
            "AI engine execution failed."
        ) from exc

    if not isinstance(result, dict):
        raise EngineContractError(
            "Engine output must be a dictionary."
        )

    return result
