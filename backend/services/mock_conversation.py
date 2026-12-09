"""Temporary conversation service for frontend integration."""


def generate_mock_response(message, history=None):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message must be a non-empty string.")

    history = history or []
    text = message.strip().lower()

    if any(word in text for word in ["strength", "talent", "skill"]):
        reply = (
            "Let's explore your hidden strengths. "
            "What is something you enjoy doing that others "
            "often find difficult?"
        )

    elif any(word in text for word in ["career", "job", "profession"]):
        reply = (
            "Let's explore possibilities beyond traditional career paths. "
            "What activities make you feel genuinely excited?"
        )

    elif any(word in text for word in ["project", "idea", "build"]):
        reply = (
            "Interesting! Let's connect your interests with "
            "creative project opportunities. "
            "What topics or problems are you curious about?"
        )

    elif any(word in text for word in ["interest", "hobby", "connect"]):
        reply = (
            "Unexpected connections often begin with curiosity. "
            "Tell me about two activities you enjoy, "
            "even if they seem completely unrelated."
        )

    elif text in ["hi", "hello", "hey"]:
        reply = (
            "Hello! Welcome to UNSEEN AI. "
            "What is something about yourself you would "
            "love to understand better?"
        )

    else:
        reply = (
            "Let's explore that further. "
            "What do you enjoy most about this, "
            "and what makes it meaningful to you?"
        )

    return {
        "reply": reply,
        "follow_up_questions": [],
        "extracted_interests": [],
        "extracted_strengths": [],
        "discovery_ready": False,
        "mode": "mock",
    }
