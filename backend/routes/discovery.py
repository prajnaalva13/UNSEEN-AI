"""Discovery dashboard routes."""

from flask import Blueprint, render_template

discovery = Blueprint("discovery", __name__)


@discovery.get("/discoveries")
def dashboard():
    return render_template("discoveries.html")


from flask import jsonify, current_app

from backend.integration.contracts import (
    success_response,
    error_response,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)


@discovery.get("/api/discovery/preview")
def discovery_preview():

    if current_app.config.get("APP_MODE") != "mock":

        return jsonify(error_response(
            "PREVIEW_DISABLED",
            "Discovery preview is unavailable."
        )), 503

    return jsonify(success_response(
        get_discovery_preview()
    ))
