import json
import pytest

from conversation_engine import ConversationService
from backend.discovery import extract_profile
from backend.recommendations import (
    discover_opportunities,
    discover_from_chat_result,
    load_knowledge
)


def test_knowledge_size():
    assert len(load_knowledge()) >= 30


def test_unique_ids():
    ids = [item["id"] for item in load_knowledge()]
    assert len(ids) == len(set(ids))


def test_unique_titles():
    titles = [item["title"] for item in load_knowledge()]
    assert len(titles) == len(set(titles))


def test_member1_integration():
    service = ConversationService(mode="mock")
    result = service.chat("I enjoy coding and drawing.")
    assert result["success"]
    discovery = discover_from_chat_result(result)
    assert "coding" in discovery["interests"]
    assert discovery["opportunities"]


def test_member1_profile():
    service = ConversationService(mode="mock")
    result = service.chat("I enjoy teaching.")
    profile = service.get_discovery_profile(result["history"])
    discovery = discover_opportunities(
        result["history"], member1_profile=profile
    )
    assert "helping" in discovery["interests"]


def test_multiple_turns():
    history = [
        {"role": "user", "content": "I enjoy coding."},
        {"role": "assistant", "content": "Tell me more."},
        {"role": "user", "content": "I also like drawing."}
    ]
    result = discover_opportunities(history)
    assert "coding" in result["interests"]
    assert "drawing" in result["interests"]


def test_assistant_messages_ignored():
    history = [
        {"role": "assistant", "content": "Try gaming and coding."},
        {"role": "user", "content": "Hello"}
    ]
    assert discover_opportunities(history)["opportunities"] == []


def test_negative_preference():
    result = discover_opportunities(
        "I dislike coding but I enjoy drawing."
    )
    assert "coding" not in result["interests"]
    assert "drawing" in result["interests"]


def test_changed_preference():
    history = [
        {"role": "user", "content": "I like coding."},
        {"role": "user", "content": "I dislike coding now."}
    ]
    assert "coding" not in extract_profile(history)["interests"]


def test_goal_extraction():
    result = discover_opportunities(
        "I enjoy coding. I want to build software."
    )
    assert result["goals"]


def test_rank_order():
    result = discover_opportunities(
        "I enjoy coding, drawing and design."
    )
    scores = [item["score"] for item in result["opportunities"]]
    assert scores == sorted(scores, reverse=True)


def test_top_k():
    result = discover_opportunities("I enjoy technology.", top_k=2)
    assert len(result["opportunities"]) <= 2


def test_cross_interest():
    result = discover_opportunities("I enjoy coding and drawing.")
    assert any(
        len(item["matched_interests"]) >= 2
        for item in result["opportunities"]
    )


def test_roadmap():
    result = discover_opportunities("I enjoy coding.")
    assert all(
        len(item["roadmap"]) == 3
        for item in result["opportunities"]
    )


def test_supporting_evidence():
    result = discover_opportunities("I enjoy drawing.")
    assert result["opportunities"][0]["supporting_evidence"]


def test_exploratory_assessment():
    result = discover_opportunities("I enjoy drawing.")
    assert result["assessment_type"] == "exploratory"


def test_json_serialization():
    json.dumps(discover_opportunities("I enjoy science."))


def test_failed_conversation():
    with pytest.raises(ValueError):
        discover_from_chat_result({"success": False})


def test_invalid_limit():
    with pytest.raises(ValueError):
        discover_opportunities("coding", top_k=0)


def test_empty_history():
    assert discover_opportunities([])["opportunities"] == []
