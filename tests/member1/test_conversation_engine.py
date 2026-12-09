import pytest

from conversation_engine import (
    ConversationEngine,
    ConversationContext,
    ConversationService
)


def test_context_initialisation():
    context = ConversationContext()
    assert context.get_history() == []


def test_context_exchange():
    context = ConversationContext()
    context.add_exchange("Hello", "Hi")
    assert len(context.get_history()) == 2


def test_context_limit():
    context = ConversationContext(max_messages=4)

    for i in range(5):
        context.add_exchange(f"User {i}", f"AI {i}")

    assert len(context.get_history()) == 4


def test_context_copy():
    context = ConversationContext()
    context.add_exchange("Hello", "Hi")

    history = context.get_history()
    history[0]["content"] = "Modified"

    assert context.get_history()[0]["content"] == "Hello"


def test_context_clear():
    context = ConversationContext()
    context.add_exchange("Hello", "Hi")
    context.clear()

    assert context.get_history() == []


@pytest.mark.parametrize("message", [
    "",
    "   ",
    None,
    123,
    "x" * 5001
])
def test_invalid_messages(message):
    engine = ConversationEngine(mode="mock")

    with pytest.raises(ValueError):
        engine.respond(message)


def test_invalid_mode():
    with pytest.raises(ValueError):
        ConversationEngine(mode="invalid")


def test_mock_response():
    engine = ConversationEngine(mode="mock")
    assert engine.respond("I enjoy drawing.")


def test_conversation_history():
    engine = ConversationEngine(mode="mock")
    engine.respond("I enjoy coding.")

    assert len(engine.get_history()) == 2


def test_contextual_response():
    engine = ConversationEngine(mode="mock")

    engine.respond("I enjoy drawing.")
    reply = engine.respond("I also enjoy coding.")

    assert "design and technology" in reply


def test_history_restoration():
    first = ConversationEngine(mode="mock")
    first.respond("I enjoy coding.")

    second = ConversationEngine(mode="mock")
    second.restore_history(first.get_history())

    assert first.get_history() == second.get_history()
    assert first.get_profile() == second.get_profile()


def test_independent_conversations():
    first = ConversationEngine(mode="mock")
    second = ConversationEngine(mode="mock")

    first.respond("I enjoy coding.")

    assert second.get_history() == []


def test_reset():
    engine = ConversationEngine(mode="mock")
    engine.respond("I enjoy drawing.")
    engine.reset()

    assert engine.get_history() == []
    assert engine.get_profile()["interest_signals"] == []


def test_invalid_history():
    engine = ConversationEngine(mode="mock")

    with pytest.raises(ValueError):
        engine.restore_history([
            {"role": "user", "content": "Hello"}
        ])


def test_profile_extraction():
    engine = ConversationEngine(mode="mock")

    engine.respond("I enjoy drawing.")
    engine.respond("I enjoy coding.")
    engine.respond("I want to start my own business.")

    profile = engine.get_profile()

    assert "creativity" in profile["interest_signals"]
    assert "technology" in profile["interest_signals"]
    assert "entrepreneurship" in profile["interest_signals"]
    assert "start my own business" in profile["stated_goals"]


def test_negative_interest():
    engine = ConversationEngine(mode="mock")
    engine.respond("I don't enjoy coding.")

    assert "technology" not in engine.get_profile()["interest_signals"]


def test_cross_interest_discovery():
    engine = ConversationEngine(mode="mock")

    engine.respond("I enjoy drawing.")
    engine.respond("I enjoy coding.")

    assert (
        "Creative technology and digital design"
        in engine.get_profile()["possible_connections"]
    )


def test_follow_up_repetition():
    engine = ConversationEngine(mode="mock")

    replies = [
        engine.respond("I enjoy drawing.")
        for _ in range(3)
    ]

    assert len(set(replies)) == 3


def test_personalised_prompt():
    engine = ConversationEngine(mode="mock")
    engine.respond("I enjoy drawing.")

    prompt = engine.build_personalised_prompt(
        "I also enjoy coding."
    )

    assert "creativity" in prompt
    assert "technology" in prompt
    assert "exploratory" in prompt
    assert "untrusted user-derived data" in prompt
    assert len(engine.get_history()) == 2


def test_service_response():
    service = ConversationService(mode="mock")
    result = service.chat("I enjoy coding.")

    assert result["success"] is True
    assert result["reply"]
    assert result["error"] is None
    assert len(result["history"]) == 2


def test_service_validation():
    service = ConversationService(mode="mock")
    result = service.chat("")

    assert result["success"] is False
    assert result["error"]["code"] == "VALIDATION_ERROR"


def test_service_discovery_profile():
    service = ConversationService(mode="mock")
    result = service.chat("I enjoy coding.")

    profile = service.get_discovery_profile(
        result["history"]
    )

    assert profile == result["profile"]


def test_service_new_conversation():
    service = ConversationService(mode="mock")
    result = service.new_conversation()

    assert result["success"] is True
    assert result["history"] == []
    assert result["profile"]["interest_signals"] == []


def test_service_json_compatibility():
    import json

    service = ConversationService(mode="mock")
    result = service.chat("I enjoy coding.")

    json.dumps(result)
