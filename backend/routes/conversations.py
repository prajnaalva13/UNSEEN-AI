"""Owner-protected conversation management."""

from flask import Blueprint, request, jsonify, current_app

from backend.database.connection import initialize_database

from backend.database.ownership import (
    create_owned,
    list_owned,
    get_owned,
    rename_owned,
    delete_owned,
)

from backend.session_security import get_session_owner

from backend.integration.contracts import (
    success_response,
    error_response,
)


conversations_api = Blueprint(
    "conversations_api",
    __name__,
    url_prefix="/api/conversations"
)


def database_path():
    path = current_app.config["DATABASE_PATH"]
    initialize_database(path)
    return path


def failure(code, message, status):
    return jsonify(error_response(code, message)), status


def not_found():
    return failure(
        "NOT_FOUND",
        "Conversation not found.",
        404
    )


@conversations_api.route("", methods=["POST"])
def create():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return failure(
            "INVALID_REQUEST",
            "A JSON object is required.",
            400
        )

    try:
        conversation = create_owned(
            database_path(),
            get_session_owner(),
            payload.get("title", "New conversation")
        )

    except ValueError as error:
        return failure("INVALID_TITLE", str(error), 400)

    return jsonify(success_response(conversation)), 201


@conversations_api.route("", methods=["GET"])
def list_all():
    records = list_owned(
        database_path(),
        get_session_owner()
    )

    return jsonify(success_response(records)), 200


@conversations_api.route("/<conversation_id>", methods=["GET"])
def retrieve(conversation_id):
    conversation = get_owned(
        database_path(),
        get_session_owner(),
        conversation_id,
        include_messages=True
    )

    if conversation is None:
        return not_found()

    return jsonify(success_response(conversation)), 200


@conversations_api.route("/<conversation_id>", methods=["PATCH"])
def rename(conversation_id):
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return failure(
            "INVALID_REQUEST",
            "A JSON object is required.",
            400
        )

    path = database_path()
    owner = get_session_owner()

    try:
        updated = rename_owned(
            path,
            owner,
            conversation_id,
            payload.get("title")
        )

    except ValueError as error:
        return failure("INVALID_TITLE", str(error), 400)

    if not updated:
        return not_found()

    conversation = get_owned(
        path,
        owner,
        conversation_id
    )

    if conversation is None:
        return not_found()

    return jsonify(success_response(conversation)), 200


@conversations_api.route("/<conversation_id>", methods=["DELETE"])
def remove(conversation_id):
    deleted = delete_owned(
        database_path(),
        get_session_owner(),
        conversation_id
    )

    if not deleted:
        return not_found()

    return jsonify(success_response({
        "id": conversation_id,
        "deleted": True
    })), 200
