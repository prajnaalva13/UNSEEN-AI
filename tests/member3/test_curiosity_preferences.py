import pytest

from conversation_engine.curiosity import (
    choose_strategy,
    exploration_preference,
    build_curiosity_guidance,
)


@pytest.mark.parametrize("message", [
    "Give me a challenge",
    "Give me a mini challenge",
    "Can you give me a challenge?",
    "Challenge me",
])
def test_explicit_challenges(message):
    assert choose_strategy(message) == "optional_challenge"


@pytest.mark.parametrize("message", [
    "No games",
    "No scenarios",
    "No more adventures",
    "Normal conversation only",
])
def test_opt_out(message):
    assert choose_strategy(message) == "natural_conversation"


def test_preference_remembered():
    history = [
        {"role": "user", "content": "No scenarios"},
        {"role": "user", "content": "I enjoy coding"},
    ]

    assert exploration_preference(history) == "disabled"

    assert choose_strategy(
        "I also enjoy drawing", history
    ) == "natural_conversation"


def test_explicit_opt_in():
    history = [
        {"role": "user", "content": "No games"},
    ]

    assert choose_strategy(
        "Start an adventure", history
    ) == "creative_scenario"

    history.append({
        "role": "user",
        "content": "Start an adventure",
    })

    assert exploration_preference(history) == "enabled"


def test_latest_preference_wins():
    history = [
        {"role": "user", "content": "No games"},
        {"role": "user", "content": "Start an adventure"},
        {"role": "user", "content": "No scenarios"},
    ]

    assert exploration_preference(history) == "disabled"


def test_assistant_cannot_change_preference():
    history = [
        {"role": "user", "content": "No scenarios"},
        {"role": "assistant", "content": "Start an adventure"},
    ]

    assert exploration_preference(history) == "disabled"


def test_skip_is_not_permanent_opt_out():
    history = [
        {"role": "user", "content": "Skip this"},
    ]

    assert exploration_preference(history) == "unspecified"


def test_direct_answer_after_opt_out():
    history = [
        {"role": "user", "content": "No scenarios"},
    ]

    assert choose_strategy(
        "What is Python?", history
    ) == "direct_answer"


def test_preference_reaches_prompt_guidance():
    history = [
        {"role": "user", "content": "No games"},
    ]

    guidance = build_curiosity_guidance(
        "What is Python?", history
    )

    assert "opted out" in guidance


def test_ordinary_adventure_reference():
    assert choose_strategy(
        "I watched an adventure movie"
    ) == "curious_exploration"


def test_ordinary_stop_reference():
    assert choose_strategy(
        "I cannot stop thinking about coding"
    ) == "curious_exploration"
