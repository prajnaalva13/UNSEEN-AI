import pytest

from backend.discovery import extract_profile
from backend.recommendations import (
    load_knowledge,
    discover_opportunities
)


def test_100_opportunities():
    assert len(load_knowledge()) == 100


def test_unique_opportunity_ids():
    ids = [item["id"] for item in load_knowledge()]
    assert len(ids) == len(set(ids))


def test_unique_opportunity_titles():
    titles = [item["title"] for item in load_knowledge()]
    assert len(titles) == len(set(titles))


def test_all_opportunities_have_roadmaps():
    assert all(
        len(item["steps"]) == 3
        for item in load_knowledge()
    )


@pytest.mark.parametrize("message,expected", [
    ("I enjoy photography.", "Photography"),
    ("I enjoy music.", "Music Production"),
    ("I enjoy chemistry.", "Chemistry Research"),
    ("I enjoy sports.", "Sports Analytics"),
    ("I enjoy geography.", "Geospatial Analysis"),
    ("I enjoy physics.", "Physics Research"),
    ("I enjoy languages.", "Language Teaching"),
    ("I enjoy databases.", "Database Administration"),
    ("I enjoy automation.", "AI Automation"),
    ("I enjoy logistics.", "Supply Chain Management"),
])
def test_expanded_recommendations(message, expected):
    result = discover_opportunities(message, top_k=100)
    titles = [item["title"] for item in result["opportunities"]]
    assert expected in titles


def test_extended_limit():
    result = discover_opportunities(
        "I enjoy coding and technology.",
        top_k=100
    )
    assert result["opportunities"]


def test_invalid_extended_limit():
    with pytest.raises(ValueError):
        discover_opportunities("coding", top_k=101)


def test_expanded_negative_preference():
    result = extract_profile(
        "I dislike photography but I enjoy music."
    )
    assert "photography" not in result["interests"]
    assert "music" in result["interests"]


def test_all_tags_recognizable():
    from backend.discovery import KEYWORDS

    tags = {
        tag
        for item in load_knowledge()
        for tag in item["tags"]
    }

    missing = tags.difference(KEYWORDS)
    assert not missing, f"Unrecognized tags: {missing}"
