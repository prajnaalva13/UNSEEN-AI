"""Validation for stored discovery results."""

import json


REQUIRED_COLLECTIONS = (
    "hidden_strengths",
    "interests",
    "opportunities",
    "unexpected_connections",
    "action_roadmap",
)

MAX_RESULT_BYTES = 512 * 1024


def valid_text(value, limit=5000):

    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value) <= limit
    )


def validate_discovery_result(result):

    if not isinstance(result, dict):
        raise ValueError("Discovery result must be an object.")

    if type(result.get("is_personalized")) is not bool:
        raise ValueError("Personalization status is required.")

    for field in REQUIRED_COLLECTIONS:

        items = result.get(field)

        if not isinstance(items, list) or len(items) > 100:
            raise ValueError(f"Invalid discovery collection: {field}")

    for interest in result["interests"]:

        if not valid_text(interest, 200):
            raise ValueError("Invalid interest.")

    for field in (
        "hidden_strengths",
        "opportunities",
        "unexpected_connections",
    ):

        for item in result[field]:

            if not isinstance(item, dict):
                raise ValueError(f"Invalid item in {field}.")

            if not valid_text(item.get("title"), 300):
                raise ValueError(f"Invalid title in {field}.")

    seen = set()

    for stage in result["action_roadmap"]:

        if not isinstance(stage, dict):
            raise ValueError("Invalid roadmap stage.")

        stage_id = stage.get("id")

        if not valid_text(stage_id, 100):
            raise ValueError("Invalid roadmap stage ID.")

        if stage_id in seen:
            raise ValueError("Duplicate roadmap stage ID.")

        seen.add(stage_id)

        for field in ("stage", "title", "description"):

            if not valid_text(stage.get(field)):
                raise ValueError(f"Invalid roadmap {field}.")

        tasks = stage.get("tasks")

        if not isinstance(tasks, list) or not 1 <= len(tasks) <= 100:
            raise ValueError("Invalid roadmap tasks.")

        if not all(valid_text(task) for task in tasks):
            raise ValueError("Invalid roadmap task.")

    try:

        encoded = json.dumps(
            result,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )

    except (TypeError, ValueError, RecursionError) as error:

        raise ValueError("Discovery result is not valid JSON.") from error

    if len(encoded.encode("utf-8")) > MAX_RESULT_BYTES:
        raise ValueError("Discovery result is too large.")

    return encoded
