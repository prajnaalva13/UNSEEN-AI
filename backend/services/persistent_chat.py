"""Persistent chat and temporary guided discovery."""

from backend.database.connection import (
    initialize_database,
    database_session,
)

from backend.services.mock_conversation import (
    generate_mock_response,
)


def original_guided_response(message, history):
    normalized = message.strip().lower().rstrip(".!?")

    uncertain_answers = {
        "i don't know",
        "i dont know",
        "idk",
        "not sure",
        "nothing",
        "no idea",
        "don't know",
        "dont know",
        "confused",
        "skip",
    }

    previous_questions = [
        item["content"]
        for item in history
        if item["role"] == "assistant"
    ]

    questions = [
        (
            "Which activity sounds most enjoyable to you? "
            "Creating things, solving problems, helping people, "
            "exploring technology, learning new facts, or something else?"
        ),
        (
            "What kind of videos or topics do you usually enjoy? "
            "For example, technology, art, business, science, "
            "entertainment or everyday life."
        ),
        (
            "When someone needs help, what would you prefer doing? "
            "Listening, explaining something, fixing a problem, "
            "organizing things, or finding new ideas?"
        ),
        (
            "Would you prefer exploring a new hobby, learning a skill, "
            "building a small project, or discovering career options?"
        ),
    ]

    result = generate_mock_response(message, history)

    if normalized in uncertain_answers:
        question = next(
            (
                item for item in questions
                if not any(
                    item in previous
                    for previous in previous_questions
                )
            ),
            None
        )

        if question:
            result["reply"] = (
                "That's okay! You don't need to have everything "
                "figured out. " + question
            )

        else:
            result["reply"] = (
                "We can skip these questions for now. "
                "Would you like to explore some example opportunities "
                "without answering more personal questions?"
            )

        return result

    if normalized in {"hi", "hello", "hey"}:
        result["reply"] = (
            "Hey! Welcome to UNSEEN AI. Let's discover new "
            "possibilities together. "
            "What do you usually enjoy doing in your free time? "
            "For example, watching videos, gaming, designing, "
            "reading or exploring technology."
        )

        return result

    if "hidden strengths" in normalized:
        result["reply"] = (
            "You don't need to know your strengths already. "
            "What is something your friends or family usually "
            "ask you to help them with? For example, explaining "
            "a topic, fixing technology or giving advice."
        )

        return result

    if "career paths" in normalized:
        result["reply"] = (
            "Let's explore some possibilities. "
            "Would you prefer creating things, solving problems, "
            "working with people or exploring technology?"
        )

        return result

    if "project idea" in normalized:
        result["reply"] = (
            "Let's find something interesting to build. "
            "Which area sounds exciting to you: technology, "
            "healthcare, education, environment, business or art?"
        )

        return result

    if "connect my interests" in normalized:
        result["reply"] = (
            "Let's start with something simple. "
            "What are two activities you enjoy? "
            "For example, gaming and coding, drawing and science, "
            "or reading and technology."
        )

        return result

    question = next(
        (
            item for item in questions
            if not any(
                item in previous
                for previous in previous_questions
            )
        ),
        None
    )

    if question:
        result["reply"] = "Thanks for sharing! " + question

    else:
        result["reply"] = (
            "Thank you for sharing your answers. "
            "Would you like to explore possible learning, "
            "career or project opportunities next?"
        )

    return result



def guided_response(message, history):
    import re

    result = original_guided_response(message, history)

    answers = [
        item["content"]
        for item in history
        if item["role"] == "user"
    ] + [message]

    starters = {
        "discover my hidden strengths",
        "explore new career paths",
        "connect my interests",
        "find a unique project idea",
        "hello", "hi", "hey"
    }

    answers = [
        answer for answer in answers
        if answer.strip().lower() not in starters
    ]

    interests = []
    strengths = []

    signals = [
        (r"\b(art|drawing|painting|design)\b",
         "Art and design", "Creative thinking"),
        (r"\b(advice|listening|helping people)\b",
         "Helping others", "Interpersonal communication"),
        (r"\b(learning|reading|new facts)\b",
         "Learning", "Curiosity"),
        (r"\b(ideas?|creativity|creating)\b",
         "Creative exploration", "Idea generation"),
        (r"\b(coding|programming|technology)\b",
         "Technology", "Technical curiosity"),
        (r"\b(science|research)\b",
         "Science", "Investigative thinking"),
        (r"\b(solving problems|puzzles)\b",
         "Problem solving", "Analytical thinking"),
        (r"\b(music|singing)\b",
         "Music", "Creative expression"),
        (r"\b(business|entrepreneurship)\b",
         "Business", "Entrepreneurial curiosity"),
        (r"\b(gaming|games)\b",
         "Gaming", "Interactive exploration")
    ]

    for answer in answers:
        text = answer.lower()

        if re.search(r"\b(not|never|hate|dislike|dont|don't)\b", text):
            continue

        for pattern, interest, strength in signals:
            if re.search(pattern, text):
                if interest not in interests:
                    interests.append(interest)
                if strength not in strengths:
                    strengths.append(strength)

    result["extracted_interests"] = interests
    result["extracted_strengths"] = strengths
    result["discovery_ready"] = len(interests) >= 2

    text = message.lower().strip()

    direct_request = any(
        phrase in text for phrase in (
            "give me my",
            "what are my",
            "tell me my",
            "my skill",
            "my interest",
            "project opportun",
            "project oppotun",
            "recommend",
            "suggest"
        )
    )

    exhausted = result["reply"].startswith(
        "Thank you for sharing your answers."
    )

    if direct_request or exhausted:
        if not interests:
            result["reply"] = (
                "I do not have enough information to identify "
                "your interests yet. Tell me one activity "
                "you genuinely enjoy."
            )
            return result

        reply = (
            "Based on what you have shared, your possible "
            "interests include " + ", ".join(interests) + ". "
            "Potential strengths worth exploring include "
            + ", ".join(strengths) + ". "
        )

        if "project" in text or exhausted:
            if "Art and design" in interests and "Learning" in interests:
                reply += (
                    "A project you could explore is a visual "
                    "learning website that explains interesting "
                    "facts through illustrations. "
                    "Start by choosing a topic and designing "
                    "three educational illustrations. "
                )
            elif "Technology" in interests:
                reply += (
                    "Try building a small digital tool that "
                    "combines technology with another interest. "
                    "Start with a simple prototype. "
                )
            else:
                reply += (
                    "Try a small project combining two of "
                    "your interests, such as a learning journal "
                    "or an educational resource. "
                )

        reply += (
            "These are preliminary suggestions based on your "
            "answers, not verified assessments of your abilities."
        )

        result["reply"] = reply
        result["follow_up_questions"] = []

    return result


def process_persistent_chat(
    conversation_id,
    message,
    database_path,
    owner_id
):
    initialize_database(database_path)

    with database_session(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")

        conversation = connection.execute(
            """
            SELECT c.* FROM conversations c
            JOIN conversation_owners o
                ON o.conversation_id = c.id
            WHERE c.id = ? AND o.owner_id = ?
            """,
            (conversation_id, owner_id)
        ).fetchone()

        if conversation is None:
            raise LookupError("Conversation not found.")

        rows = connection.execute(
            """
            SELECT role, content FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT 40
            """,
            (conversation_id,)
        ).fetchall()

        history = [
            dict(row) for row in reversed(rows)
        ]

        result = guided_response(message, history)

        reply = result.get("reply")

        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Invalid assistant response.")

        if len(reply) > 50000:
            raise ValueError("Assistant response is too long.")

        first_message = connection.execute(
            """
            SELECT COUNT(*) FROM messages
            WHERE conversation_id = ?
            AND role = 'user'
            """,
            (conversation_id,)
        ).fetchone()[0] == 0

        connection.executemany(
            """
            INSERT INTO messages
            (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            [
                (conversation_id, "user", message),
                (conversation_id, "assistant", reply),
            ]
        )

        title = conversation["title"]

        if first_message and title == "New conversation":
            title = message[:45]

            if len(message) > 45:
                title += "..."

        connection.execute(
            """
            UPDATE conversations
            SET title = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (title, conversation_id)
        )

        result["conversation_id"] = conversation_id
        result["persistent"] = True

        return result
