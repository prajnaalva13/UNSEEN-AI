import json

from backend.database.discovery_validation import (
    validate_discovery_result,
)

from backend.integration.engine_adapter import EngineContractError


def require_text(value, field, limit=5000):
    if not isinstance(value, str):
        raise EngineContractError(f"{field} must be text.")

    value = value.strip()

    if not value or len(value) > limit:
        raise EngineContractError(f"{field} contains invalid text.")

    return value


def require_text_list(value, field, minimum=1, maximum=100):
    if not isinstance(value, list):
        raise EngineContractError(f"{field} must be a list.")

    if not minimum <= len(value) <= maximum:
        raise EngineContractError(f"{field} has an invalid item count.")

    return [
        require_text(item, field)
        for item in value
    ]


def validate_discovery_response(result):
    """Validate discovery output against the proposed dashboard contract."""

    try:
        encoded = validate_discovery_result(result)
        cleaned = json.loads(encoded)

    except (ValueError, TypeError, RecursionError) as exc:
        raise EngineContractError(
            "Invalid discovery response structure."
        ) from exc

    for strength in cleaned["hidden_strengths"]:
        for field in ("title", "description", "evidence"):
            strength[field] = require_text(
                strength.get(field),
                field,
            )

    cleaned["interests"] = list(dict.fromkeys(
        require_text_list(
            cleaned["interests"],
            "interests",
            minimum=0,
        )
    ))

    allowed_categories = {
        "career",
        "project",
        "learning",
        "business",
    }

    for opportunity in cleaned["opportunities"]:
        for field in ("title", "description", "reason"):
            opportunity[field] = require_text(
                opportunity.get(field),
                field,
            )

        category = require_text(
            opportunity.get("category"),
            "category",
            limit=30,
        ).lower()

        if category not in allowed_categories:
            raise EngineContractError(
                "Invalid opportunity category."
            )

        opportunity["category"] = category

        opportunity["action_steps"] = require_text_list(
            opportunity.get("action_steps"),
            "action_steps",
        )

    for connection in cleaned["unexpected_connections"]:
        for field in (
            "title",
            "description",
            "reason",
            "first_step",
        ):
            connection[field] = require_text(
                connection.get(field),
                field,
            )

        interests = require_text_list(
            connection.get("interests"),
            "connection interests",
            minimum=2,
        )

        if len({item.casefold() for item in interests}) < 2:
            raise EngineContractError(
                "A connection requires distinct interests."
            )

        connection["interests"] = interests

    for stage in cleaned["action_roadmap"]:
        for field in ("stage", "title", "description", "duration"):
            stage[field] = require_text(
                stage.get(field),
                field,
            )

        stage["tasks"] = require_text_list(
            stage.get("tasks"),
            "roadmap tasks",
        )

    try:
        validate_discovery_result(cleaned)

    except (ValueError, TypeError, RecursionError) as exc:
        raise EngineContractError(
            "Normalized discovery response is invalid."
        ) from exc

    return cleaned
