"""UNSEEN AI chatbot workspace routes."""

from flask import Blueprint, render_template, current_app

chat = Blueprint("chat", __name__)


@chat.get("/chat")
def workspace():
    return render_template(
        "chat.html",
        app_mode=current_app.config.get("APP_MODE", "mock"),
        external_ai_enabled=bool(
            current_app.config.get("APP_MODE") == "live"
            and current_app.config.get("ENABLE_MEMBER1_ENGINE")
        ),
    )
