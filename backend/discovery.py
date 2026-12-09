import re
from conversation_engine.profile import UserProfileExtractor

KEYWORDS = {
    "coding": ["coding", "programming", "python", "software"],
    "drawing": ["drawing", "painting", "sketching", "art"],
    "technology": ["technology", "tech", "computers", "ai"],
    "helping": ["helping", "help people", "volunteering"],
    "math": ["math", "mathematics", "numbers"],
    "business": ["business", "startup", "entrepreneur"],
    "writing": ["writing", "stories", "blogging"],
    "design": ["design", "designing"],
    "creativity": ["creative", "creativity"],
    "teaching": ["teaching", "explaining", "mentoring"],
    "science": ["science", "research", "experiments"],
    "environment": ["environment", "sustainability"],
    "nature": ["nature", "plants", "wildlife"],
    "gaming": ["gaming", "games"],
    "health": ["health", "medicine", "healthcare"],
    "biology": ["biology"],
    "electronics": ["electronics", "circuits"],
    "leadership": ["leadership", "leading"],
    "finance": ["finance", "money"],
    "communication": ["communication", "speaking"],
    "analysis": ["analysis", "analyzing"],
    "marketing": ["marketing"],
    "security": ["security", "cybersecurity"],
    "engineering": ["engineering"],
    "social media": ["social media"],
    "problem solving": ["problem solving", "solving problems"],
    "video": ["video", "videos", "editing videos"],
    "statistics": ["statistics"],
    "innovation": ["innovation", "inventing"],
    "curiosity": ["curiosity", "curious"],
    "social impact": ["social impact", "community"]
}

CATEGORY_MAP = {
    "creativity": "creativity",
    "technology": "technology",
    "helping_others": "helping",
    "entrepreneurship": "business",
    "research": "science",
    "problem_solving": "problem solving",
    "communication": "communication",
    "leadership": "leadership"
}


def normalize_history(conversation):
    if isinstance(conversation, str):
        return [{"role": "user", "content": conversation}]

    if not isinstance(conversation, list):
        return []

    history = []

    for item in conversation:
        if isinstance(item, str):
            history.append({"role": "user", "content": item})
        elif isinstance(item, dict):
            if item.get("role") == "user":
                content = item.get("content")
                if isinstance(content, str):
                    history.append({
                        "role": "user",
                        "content": content
                    })

    return history


def extract_profile(conversation, member1_profile=None):
    history = normalize_history(conversation)
    extractor = UserProfileExtractor()

    base = member1_profile
    if base is None:
        base = extractor.extract(history)

    evidence = {}
    excluded = set()

    for message in history:
        for sentence in re.split(r"[.!?;]+", message["content"]):
            text = sentence.lower()

            for tag, synonyms in KEYWORDS.items():
                matches = [
                    word for word in synonyms
                    if re.search(r"\b" + re.escape(word) + r"\b", text)
                ]

                if not matches:
                    continue

                positive = any(
                    not extractor.is_negative_statement(text, word)
                    for word in matches
                )

                if positive:
                    excluded.discard(tag)
                    evidence.setdefault(tag, [])

                    if sentence.strip() not in evidence[tag]:
                        evidence[tag].append(sentence.strip())
                else:
                    excluded.add(tag)
                    evidence.pop(tag, None)

    for category in base.get("interest_signals", []):
        tag = CATEGORY_MAP.get(category)

        if tag and tag not in excluded:
            if history:
                category_words = extractor.INTERESTS.get(category, [])
                latest_positive = None

                for message in history:
                    for sentence in re.split(r"[.!?;]+", message["content"]):
                        text = sentence.lower()
                        matches = [
                            word for word in category_words
                            if re.search(r"\b" + re.escape(word) + r"\b", text)
                        ]
                        if matches:
                            latest_positive = any(
                                not extractor.is_negative_statement(text, word)
                                for word in matches
                            )

                if latest_positive is False:
                    continue

            evidence.setdefault(
                tag,
                base.get("interest_evidence", {}).get(category, [])
            )

    interests = sorted(evidence)

    return {
        "interests": interests,
        "interest_evidence": evidence,
        "excluded_interests": sorted(excluded),
        "goals": base.get("stated_goals", []),
        "possible_connections": base.get("possible_connections", []),
        "assessment_type": "exploratory",
        "follow_up_questions": (
            [
                "What activities do you enjoy?",
                "What would you like to learn or achieve?"
            ]
            if len(interests) < 2 else
            [
                "Which opportunity would you like to explore?",
                "How much time can you dedicate to learning?"
            ]
        )
    }


# Expanded knowledge base vocabulary
KEYWORDS.update({
    "ai": ["ai", "artificial intelligence", "machine learning", "deep learning"],
    "networking": ["networking", "computer networks", "routers"],
    "automation": ["automation", "automating", "automate"],
    "databases": ["database", "databases", "sql"],
    "testing": ["testing", "debugging", "software testing"],
    "psychology": ["psychology", "human behavior", "human behaviour"],
    "photography": ["photography", "taking photos", "taking pictures"],
    "languages": ["languages", "language learning", "translation", "linguistics"],
    "organization": ["organization", "organisation", "organizing", "planning"],
    "logistics": ["logistics", "supply chain", "transportation"],
    "music": ["music", "singing", "instruments", "composing"],
    "architecture": ["architecture", "buildings", "architectural design"],
    "physics": ["physics", "mechanics"],
    "chemistry": ["chemistry", "chemical science"],
    "food": ["food", "cooking", "nutrition"],
    "geography": ["geography", "mapping", "maps", "gis"],
    "sports": ["sports", "cricket", "football", "basketball", "athletics"],
    "fitness": ["fitness", "exercise", "workouts"]
})


# Research vocabulary fix
KEYWORDS["research"] = [
    "research", "investigation", "scientific research",
    "researching", "experiments"
]
