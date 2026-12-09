from copy import deepcopy

from backend.integration.engine_adapter import (
    load_engine,
    execute_engine,
    EngineContractError,
)

from backend.integration.conversation_validation import (
    validate_text_list,
)

from backend.integration.discovery_validation import (
    validate_discovery_response,
)


def prepare_discovery_payload(
    history,
    interests=None,
    strengths=None,
    user_profile=None,
):
    """Prepare input for the proposed discovery engine contract."""

    if not isinstance(history, list):
        raise EngineContractError("History must be a list.")

    if not history or len(history) > 100:
        raise EngineContractError("Invalid history length.")

    normalized_history = []

    for item in history:
        if not isinstance(item, dict):
            raise EngineContractError("Invalid history record.")

        role = item.get("role")
        content = item.get("content")

        if role not in ("user", "assistant"):
            raise EngineContractError("Invalid history role.")

        if not isinstance(content, str) or not content.strip():
            raise EngineContractError("Invalid history content.")

        limit = 4000 if role == "user" else 50000

        if len(content) > limit:
            raise EngineContractError("History content is too long.")

        normalized_history.append({
            "role": role,
            "content": content.strip(),
        })

    if not any(
        item["role"] == "user"
        for item in normalized_history
    ):
        raise EngineContractError(
            "Discovery requires user conversation input."
        )

    if interests is None:
        interests = []

    if strengths is None:
        strengths = []

    if user_profile is None:
        user_profile = {}

    if not isinstance(user_profile, dict):
        raise EngineContractError(
            "User profile must be a dictionary."
        )

    return {
        "history": normalized_history,
        "interests": validate_text_list(
            interests,
            "interests",
        ),
        "strengths": validate_text_list(
            strengths,
            "strengths",
        ),
        "user_profile": deepcopy(user_profile),
    }


class DiscoveryEngineService:
    """Execute a configured synchronous discovery engine."""

    def __init__(
        self,
        module_name=None,
        function_name=None,
        engine=None,
    ):
        if engine is None:
            if not module_name or not function_name:
                raise EngineContractError(
                    "Discovery engine configuration is missing."
                )

            engine = load_engine(
                module_name,
                function_name,
            )

        if not callable(engine):
            raise EngineContractError(
                "Discovery engine must be callable."
            )

        self.engine = engine

    def discover(
        self,
        history,
        interests=None,
        strengths=None,
        user_profile=None,
    ):
        payload = prepare_discovery_payload(
            history,
            interests,
            strengths,
            user_profile,
        )

        result = execute_engine(
            self.engine,
            payload,
        )

        return validate_discovery_response(result)
