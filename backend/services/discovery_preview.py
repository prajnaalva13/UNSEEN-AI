"""Illustrative discovery data for frontend development."""


from backend.services.opportunity_preview import get_opportunity_preview


from backend.services.connection_preview import get_connection_preview


from backend.services.roadmap_preview import get_roadmap_preview


def get_discovery_preview():

    return {
        "mode": "mock",
        "is_personalized": False,
        "hidden_strengths": [
            {
                "title": "Analytical Thinking",
                "description": (
                    "Breaking complex problems into "
                    "smaller, manageable parts."
                ),
                "evidence": (
                    "Example: enjoying puzzles and "
                    "logical challenges."
                ),
            },
            {
                "title": "Technical Curiosity",
                "description": (
                    "Exploring how technology and "
                    "different systems work."
                ),
                "evidence": (
                    "Example: experimenting with "
                    "software and digital tools."
                ),
            },
            {
                "title": "Creative Communication",
                "description": (
                    "Explaining ideas in understandable "
                    "and engaging ways."
                ),
                "evidence": (
                    "Example: helping others understand "
                    "difficult concepts."
                ),
            },
        ],
        "interests": [
            "Technology",
            "Problem Solving",
            "Creative Thinking",
            "Continuous Learning",
            "Communication",
        ],
        "opportunities": get_opportunity_preview(),
        "unexpected_connections": get_connection_preview(),
        "action_roadmap": get_roadmap_preview(),
    }
