"""Creative exploration worlds for UNSEEN AI."""

WORLDS = {
    "city_of_secrets": {
        "title": "City of Secrets",
        "theme": "Mystery, innovation and problem solving",
    },
    "infinite_library": {
        "title": "The Infinite Library",
        "theme": "Curiosity, research and storytelling",
    },
    "lost_space_station": {
        "title": "The Lost Space Station",
        "theme": "Technology, teamwork and resourcefulness",
    },
    "impossible_lab": {
        "title": "The Impossible Laboratory",
        "theme": "Experimentation, creativity and invention",
    },
    "forest_of_choices": {
        "title": "The Forest of Choices",
        "theme": "Empathy, observation and decision making",
    },
    "unwritten_world": {
        "title": "The Unwritten World",
        "theme": "Imagination, design and new possibilities",
    },
}


def build_scenario_guidance(strategy):
    if strategy not in {
        "creative_scenario",
        "creative_invitation",
    }:
        return ""

    worlds = "; ".join(
        item["title"] + ": " + item["theme"]
        for item in WORLDS.values()
    )

    return (
        "CREATIVE EXPLORATION WORLDS: " + worlds
        + ". Use these as inspiration, not fixed scripts. "
        "Adapt the setting to the user's actual interests. "
        "For an invitation, ask permission before beginning. "
        "For an explicitly requested scenario, create one short "
        "immersive situation with three or four meaningful choices. "
        "Allow a custom answer or skipping. "
        "For a requested scenario, use the explicitly selected world. "
        "End the scenario with three or four numbered choices, "
        "each on its own line, numbered 1 through 4. "
        "Keep each choice short and meaningful. "
        "Do not use numbered lists elsewhere in that scenario. "

        "Do not interpret a single choice as a verified talent. "
        "Do not claim that images or clickable buttons are displayed. "
        "Respect user preferences and answer direct requests first."
    )
