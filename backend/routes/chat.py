"""UNSEEN AI chatbot workspace routes."""

from flask import Blueprint, render_template

chat = Blueprint("chat", __name__)


@chat.get("/chat")
def workspace():
    return render_template("chat.html")
