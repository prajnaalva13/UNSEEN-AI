import pytest

from backend.integration.discovery_service import (
    DiscoveryEngineService,
    prepare_discovery_payload,
)

from backend.integration.engine_adapter import (
    EngineContractError,
    EngineExecutionError,
    EngineUnavailableError,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)


def example_history():
    return [
        {
            "role": "assistant",
            "content": "What activities do you enjoy?",
        },
        {
            "role": "user",
            "content": "I enjoy programming.",
        },
    ]


def example_engine(payload):
    return get_discovery_preview()


def test_default_payload():
    result = prepare_discovery_payload(
        example_history()
    )

    assert result["interests"] == []
    assert result["strengths"] == []
    assert result["user_profile"] == {}
    assert len(result["history"]) == 2


def test_context_preserved():
    result = prepare_discovery_payload(
        example_history(),
        ["Technology"],
        ["Problem solving"],
        {"goal": "Explore opportunities"},
    )

    assert result["interests"] == ["Technology"]
    assert result["strengths"] == ["Problem solving"]
    assert result["user_profile"]["goal"] == "Explore opportunities"


@pytest.mark.parametrize("history", [
    None, [], {}, "invalid", 123
])
def test_invalid_history(history):
    with pytest.raises(EngineContractError):
        prepare_discovery_payload(history)


@pytest.mark.parametrize("record", [
    None,
    {},
    {"role": "system", "content": "Invalid"},
    {"role": "user", "content": ""},
    {"role": "user", "content": 123},
    {"role": "user", "content": "a" * 4001},
    {"role": "assistant", "content": "a" * 50001},
])
def test_invalid_history_record(record):
    with pytest.raises(EngineContractError):
        prepare_discovery_payload([record])


def test_user_input_required():
    with pytest.raises(EngineContractError):
        prepare_discovery_payload([
            {
                "role": "assistant",
                "content": "Hello",
            }
        ])


def test_history_limit():
    history = [
        {"role": "user", "content": "Hello"}
        for _ in range(101)
    ]

    with pytest.raises(EngineContractError):
        prepare_discovery_payload(history)


def test_history_normalization():
    result = prepare_discovery_payload([
        {
            "role": "user",
            "content": "  I enjoy coding.  ",
        }
    ])

    assert result["history"][0]["content"] == "I enjoy coding."


def test_duplicate_interests_removed():
    result = prepare_discovery_payload(
        example_history(),
        interests=["Technology", " Technology "],
    )

    assert result["interests"] == ["Technology"]


def test_invalid_interests():
    with pytest.raises(EngineContractError):
        prepare_discovery_payload(
            example_history(),
            interests="Technology",
        )


def test_invalid_strengths():
    with pytest.raises(EngineContractError):
        prepare_discovery_payload(
            example_history(),
            strengths=[None],
        )


def test_invalid_profile():
    with pytest.raises(EngineContractError):
        prepare_discovery_payload(
            example_history(),
            user_profile=[],
        )


def test_profile_is_copied():
    profile = {"goals": ["Learning"]}

    result = prepare_discovery_payload(
        example_history(),
        user_profile=profile,
    )

    result["user_profile"]["goals"].append("Business")

    assert profile["goals"] == ["Learning"]


def test_successful_discovery():
    service = DiscoveryEngineService(
        engine=example_engine
    )

    result = service.discover(example_history())

    assert len(result["opportunities"]) > 0
    assert len(result["action_roadmap"]) > 0


def test_example_remains_non_personalized():
    service = DiscoveryEngineService(
        engine=example_engine
    )

    result = service.discover(example_history())

    assert result["is_personalized"] is False


def test_engine_receives_context():
    received = {}

    def engine(payload):
        received.update(payload)
        return example_engine(payload)

    service = DiscoveryEngineService(engine=engine)

    service.discover(
        example_history(),
        interests=["Technology"],
        strengths=["Creativity"],
    )

    assert received["interests"] == ["Technology"]
    assert received["strengths"] == ["Creativity"]
    assert len(received["history"]) == 2


def test_invalid_engine_response():
    service = DiscoveryEngineService(
        engine=lambda payload: {}
    )

    with pytest.raises(EngineContractError):
        service.discover(example_history())


def test_engine_failure():
    def failing_engine(payload):
        raise RuntimeError("Internal failure")

    service = DiscoveryEngineService(
        engine=failing_engine
    )

    with pytest.raises(EngineExecutionError):
        service.discover(example_history())


def test_missing_configuration():
    with pytest.raises(EngineContractError):
        DiscoveryEngineService()


def test_missing_module():
    with pytest.raises(EngineUnavailableError):
        DiscoveryEngineService(
            module_name="unseen_missing_discovery_engine",
            function_name="discover_opportunities",
        )


def test_invalid_callable():
    with pytest.raises(EngineContractError):
        DiscoveryEngineService(engine=123)


def test_invalid_input_does_not_execute_engine():
    calls = []

    def engine(payload):
        calls.append(payload)
        return example_engine(payload)

    service = DiscoveryEngineService(engine=engine)

    with pytest.raises(EngineContractError):
        service.discover([])

    assert calls == []
