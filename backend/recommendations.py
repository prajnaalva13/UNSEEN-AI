import json
import re
from pathlib import Path

from backend.discovery import extract_profile, KEYWORDS, normalize_history

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "knowledge.json"


def load_knowledge():
    with DATA_PATH.open(encoding="utf-8-sig") as file:
        return json.load(file)


def discover_opportunities(conversation, member1_profile=None, top_k=5):
    if not isinstance(top_k, int) or not 1 <= top_k <= 100:
        raise ValueError("top_k must be between 1 and 100")

    profile = extract_profile(conversation, member1_profile)

    interests = set(profile["interests"])

    user_text = " ".join(
        message["content"].lower()
        for message in normalize_history(conversation)
    )

    direct_interests = {
        tag for tag in interests
        if any(
            re.search(r"\b" + re.escape(word) + r"\b", user_text)
            for word in KEYWORDS.get(tag, [tag])
        )
    }
    excluded = set(profile["excluded_interests"])
    goal_text = " ".join(profile["goals"]).lower()
    results = []

    for opportunity in load_knowledge():
        tags = set(opportunity["tags"])
        matched = interests.intersection(tags)

        if not matched or tags.intersection(excluded):
            continue

        goal_matches = {
            tag for tag in tags
            if any(
                re.search(r"\b" + re.escape(word) + r"\b", goal_text)
                for word in KEYWORDS.get(tag, [tag])
            )
        }

        cross_interest_bonus = 2 if len(matched) >= 2 else 0

        direct_matches = matched.intersection(direct_interests)

        score = (
            3 * len(matched)
            + 2 * len(goal_matches)
            + cross_interest_bonus
            + 5 * len(direct_matches)
        )

        matched_list = sorted(matched)

        evidence = list(dict.fromkeys(
            sentence
            for tag in matched_list
            for sentence in profile["interest_evidence"].get(tag, [])
        ))

        connection = (
            "Explore combining "
            + " and ".join(matched_list)
            + " through "
            + opportunity["title"]
            if len(matched) >= 2 else
            "Explore applying "
            + matched_list[0]
            + " in "
            + opportunity["title"]
        )

        steps = opportunity["steps"]

        results.append({
            "id": opportunity["id"],
            "title": opportunity["title"],
            "score": score,
            "matched_interests": matched_list,
            "matched_goals": sorted(goal_matches),
            "potential_strength": opportunity["strength"],
            "strength_status": "hypothesis_to_explore",
            "supporting_evidence": evidence,
            "reason": (
                "Suggested because it connects with your interest in "
                + ", ".join(matched_list)
                + ". Try a small project to assess your fit."
            ),
            "unexpected_connection": connection,
            "action_steps": steps,
            "roadmap": [
                {
                    "phase": index + 1,
                    "task": step
                }
                for index, step in enumerate(steps)
            ]
        })

    results.sort(
        key=lambda item: (
            -item["score"],
            -len(item["matched_interests"]),
            item["id"]
        )
    )

    results = results[:top_k]

    return {
        "interests": profile["interests"],
        "goals": profile["goals"],
        "interest_evidence": profile["interest_evidence"],
        "excluded_interests": profile["excluded_interests"],
        "possible_connections": profile["possible_connections"],
        "potential_strengths": sorted({
            item["potential_strength"] for item in results
        }),
        "opportunities": results,
        "follow_up_questions": profile["follow_up_questions"],
        "assessment_type": "exploratory",
        "recommendation_method": "weighted_knowledge_matching",
        "disclaimer": (
            "These are possibilities to explore, "
            "not verified abilities or guaranteed career outcomes."
        )
    }


def discover_from_chat_result(chat_result, top_k=5):
    if not isinstance(chat_result, dict) or not chat_result.get("success"):
        raise ValueError("A successful conversation result is required")

    return discover_opportunities(
        chat_result.get("history", []),
        member1_profile=chat_result.get("profile"),
        top_k=top_k
    )


if __name__ == "__main__":
    message = input("Tell me about your interests: ")
    print(json.dumps(discover_opportunities(message), indent=2))
