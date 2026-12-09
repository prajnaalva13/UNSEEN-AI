import pytest

from backend.integration.member2_adapter import (
    create_discovery_adapter,
)
from backend.integration.discovery_validation import (
    validate_discovery_response,
)
from backend.integration.engine_adapter import (
    EngineContractError,
)


@pytest.fixture
def adapter():
    return create_discovery_adapter()


@pytest.fixture
def history():
    return [
        {
            "role": "user",
            "content": "I enjoy coding and drawing.",
        },
        {
            "role": "assistant",
            "content": "What would you like to create?",
        },
        {
            "role": "user",
            "content": (
                "I like design and creative technology."
            ),
        },
    ]


def test_adapter_returns_personalized_result(adapter, history):
    result = adapter({"history": history})
    assert result["is_personalized"] is True


def test_adapter_mode(adapter, history):
    result = adapter({"history": history})
    assert result["mode"] == "member2_knowledge_matching"


def test_dashboard_contract(adapter, history):
    result = adapter({"history": history})
    assert validate_discovery_response(result) == result


def test_interests_present(adapter, history):
    assert adapter({"history": history})["interests"]


def test_opportunities_present(adapter, history):
    assert adapter({"history": history})["opportunities"]


def test_opportunity_categories(adapter, history):
    result = adapter({"history": history})
    assert all(
        item["category"] == "learning"
        for item in result["opportunities"]
    )


def test_strength_evidence(adapter, history):
    result = adapter({"history": history})
    assert result["hidden_strengths"]
    assert all(
        item["evidence"]
        for item in result["hidden_strengths"]
    )


def test_strengths_are_unique(adapter, history):
    result = adapter({"history": history})
    titles = [
        item["title"].casefold()
        for item in result["hidden_strengths"]
    ]
    assert len(titles) == len(set(titles))


def test_connections_are_distinct(adapter, history):
    result = adapter({"history": history})
    assert result["unexpected_connections"]
    for item in result["unexpected_connections"]:
        assert len({
            value.casefold()
            for value in item["interests"]
        }) >= 2


def test_roadmap_contains_tasks(adapter, history):
    result = adapter({"history": history})
    assert result["action_roadmap"]
    assert all(
        stage["tasks"]
        for stage in result["action_roadmap"]
    )


def test_roadmap_ids_unique(adapter, history):
    result = adapter({"history": history})
    ids = [
        stage["id"]
        for stage in result["action_roadmap"]
    ]
    assert len(ids) == len(set(ids))


def test_no_invented_results(adapter):
    result = adapter({
        "history": [
            {"role": "user", "content": "Hello"}
        ]
    })
    assert result["opportunities"] == []
    assert result["hidden_strengths"] == []
    assert result["action_roadmap"] == []


def test_assistant_interests_not_used(adapter):
    result = adapter({
        "history": [
            {"role": "user", "content": "Hello"},
            {
                "role": "assistant",
                "content": "I enjoy coding and drawing.",
            },
        ]
    })
    assert result["opportunities"] == []


@pytest.mark.parametrize(
    "payload",
    [None, [], "invalid", {}, {"history": "invalid"}],
)
def test_invalid_payload(adapter, payload):
    with pytest.raises(EngineContractError):
        adapter(payload)


def test_invalid_engine():
    with pytest.raises(EngineContractError):
        create_discovery_adapter(engine=123)


def test_invalid_engine_response(history):
    adapter = create_discovery_adapter(
        engine=lambda *args, **kwargs: None
    )
    with pytest.raises(EngineContractError):
        adapter({"history": history})


def test_disclaimer(adapter, history):
    result = adapter({"history": history})
    assert "not verified" in result["disclaimer"]
