from backend.recommendations import discover_opportunities
from backend.integration.discovery_validation import (
    validate_discovery_response,
)
from backend.integration.engine_adapter import EngineContractError


def create_discovery_adapter(engine=None):
    """Translate Member 2 results into the dashboard contract."""

    recommendation_engine = (
        discover_opportunities if engine is None else engine
    )

    if not callable(recommendation_engine):
        raise EngineContractError(
            "Discovery engine must be callable."
        )

    def discover(payload):
        if not isinstance(payload, dict):
            raise EngineContractError(
                "Discovery payload must be a dictionary."
            )

        history = payload.get("history")

        if not isinstance(history, list):
            raise EngineContractError(
                "Conversation history must be a list."
            )

        result = recommendation_engine(history, top_k=5)

        if not isinstance(result, dict):
            raise EngineContractError(
                "Invalid recommendation engine output."
            )

        interests = result.get("interests", [])
        recommendations = result.get("opportunities", [])

        if not isinstance(interests, list):
            raise EngineContractError("Invalid interests.")

        if not isinstance(recommendations, list):
            raise EngineContractError("Invalid opportunities.")

        strengths = []
        opportunities = []
        connections = []
        roadmap = []
        seen_strengths = set()

        for index, item in enumerate(recommendations, start=1):
            title = item["title"]
            matched = list(dict.fromkeys(
                item["matched_interests"]
            ))
            steps = item["action_steps"]
            evidence = item.get("supporting_evidence", [])
            strength = item.get("potential_strength")

            if strength and evidence:
                strength_key = strength.casefold()

                if strength_key not in seen_strengths:
                    strengths.append({
                        "title": strength,
                        "description": (
                            f"A possible strength to explore "
                            f"through {title}. This is not "
                            "a verified ability."
                        ),
                        "evidence": " | ".join(evidence)[:4500],
                    })
                    seen_strengths.add(strength_key)

            opportunities.append({
                "id": item["id"],
                "title": title,
                "category": "learning",
                "description": (
                    f"Explore {title} through your interests "
                    f"in {', '.join(matched)}."
                ),
                "reason": item["reason"],
                "action_steps": steps,
                "matched_interests": matched,
                "category_basis": "exploratory_learning",
            })

            if len({value.casefold() for value in matched}) >= 2:
                connections.append({
                    "title": f"{title}: interest connection",
                    "description": item["unexpected_connection"],
                    "reason": item["reason"],
                    "interests": matched,
                    "first_step": steps[0],
                })

            roadmap.append({
                "id": f"member2-stage-{index}",
                "stage": f"Stage {index}",
                "title": f"Explore {title}",
                "description": (
                    "Try these activities to investigate "
                    "whether this opportunity suits you."
                ),
                "duration": "Self-paced",
                "tasks": steps,
            })

        response = {
            "mode": "member2_knowledge_matching",
            "is_personalized": True,
            "hidden_strengths": strengths,
            "interests": interests,
            "opportunities": opportunities,
            "unexpected_connections": connections,
            "action_roadmap": roadmap,
            "disclaimer": (
                "These are exploratory possibilities, "
                "not verified talents or guaranteed outcomes."
            ),
            "recommendation_method": (
                "weighted_knowledge_matching"
            ),
        }

        return validate_discovery_response(response)

    return discover
