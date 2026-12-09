import pytest
from backend.recommendations import discover_opportunities

@pytest.mark.parametrize("message,expected", [
    ("I like drawing and design", "UI/UX Design"),
    ("I enjoy math and statistics", "Data Science"),
    ("I like teaching and helping people", "Educational Technology"),
    ("I enjoy business and leadership", "Entrepreneurship"),
    ("I like gaming and coding", "Game Development"),
    ("I enjoy nature and environment", "Environmental Technology"),
    ("I like electronics and engineering", "Robotics"),
    ("I enjoy writing and videos", "Content Creation")
])
def test_recommendations(message, expected):
    result = discover_opportunities(message)
    titles = [item["title"] for item in result["opportunities"]]
    assert expected in titles

@pytest.mark.parametrize("message", ["", "hello"])
def test_insufficient_input(message):
    result = discover_opportunities(message)
    assert result["opportunities"] == []
    assert result["follow_up_questions"]
