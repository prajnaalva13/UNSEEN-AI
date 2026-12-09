from backend.services.persistent_chat import guided_response
from backend.integration.discovery_validation import validate_discovery_response
from backend.integration.engine_adapter import EngineContractError


def generate_local_discovery(payload):
    """Temporary rule-based discovery, not Gemini-generated."""

    history = payload.get("history", [])

    users = [
        item["content"]
        for item in history
        if item["role"] == "user"
    ]

    if not users:
        raise EngineContractError("Conversation input is required.")

    analysis = guided_response(
        users[-1],
        history
    )

    interests = analysis["extracted_interests"]
    strengths = analysis["extracted_strengths"]

    if len(interests) < 2:
        raise EngineContractError(
            "More conversation input is required."
        )

    hidden_strengths = []

    for strength in strengths:
        hidden_strengths.append({
            "title": strength,
            "description": (
                "A potential strength worth exploring "
                "through practical activities."
            ),
            "evidence": (
                "Preliminary keyword-based inference "
                "from your conversation."
            )
        })

    if "Art and design" in interests and "Learning" in interests:
        title = "Visual Learning Website"
        description = (
            "Create illustrations that explain "
            "interesting educational facts."
        )
        reason = (
            "Combines your reported interest "
            "in art and learning."
        )
        tasks = [
            "Choose an educational topic",
            "Design three explanatory illustrations",
            "Create a simple website or digital portfolio",
            "Collect feedback and improve your design"
        ]
        connection_interests = [
            "Art and design",
            "Learning"
        ]

    else:
        connection_interests = interests[:2]

        title = "Interest Exploration Project"

        description = (
            "Create a small project combining "
            + " and ".join(connection_interests) + "."
        )

        reason = (
            "These interests were identified "
            "from your conversation."
        )

        tasks = [
            "Research both interest areas",
            "Identify a useful connection between them",
            "Build a small prototype",
            "Evaluate what you enjoyed and learned"
        ]

    result = {
        "mode": "local_rule_based",
        "is_personalized": True,

        "hidden_strengths": hidden_strengths,

        "interests": interests,

        "opportunities": [
            {
                "id": "local-project-001",
                "title": title,
                "category": "project",
                "description": description,
                "reason": reason,
                "action_steps": tasks
            }
        ],

        "unexpected_connections": [
            {
                "id": "local-connection-001",
                "title": title,
                "interests": connection_interests,
                "description": description,
                "reason": reason,
                "first_step": tasks[0]
            }
        ],

        "action_roadmap": [
            {
                "id": "local-stage-001",
                "stage": "Explore",
                "title": "Understand the opportunity",
                "duration": "1-2 days",
                "description": "Research your selected project.",
                "tasks": tasks[:2]
            },
            {
                "id": "local-stage-002",
                "stage": "Experiment",
                "title": "Build and evaluate",
                "duration": "1-2 weeks",
                "description": "Try the project and reflect.",
                "tasks": tasks[2:]
            }
        ],

        "disclaimer": (
            "These are preliminary rule-based suggestions, "
            "not Gemini-generated discoveries or verified "
            "assessments of your abilities."
        )
    }

    return validate_discovery_response(result)
