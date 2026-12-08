import re


class UserProfileExtractor:

    INTERESTS = {
        "creativity": [
            "drawing", "painting", "design", "art",
            "photography", "writing", "music"
        ],
        "technology": [
            "coding", "programming", "software",
            "technology", "computers", "robotics",
            "cybersecurity"
        ],
        "helping_others": [
            "helping", "teaching", "mentoring",
            "volunteering"
        ],
        "entrepreneurship": [
            "business", "startup", "entrepreneur",
            "marketing"
        ],
        "research": [
            "research", "science", "experiments",
            "discovering"
        ],
        "problem_solving": [
            "problem solving", "puzzles",
            "mathematics", "logical thinking"
        ],
        "communication": [
            "public speaking", "presenting",
            "communication", "storytelling"
        ],
        "leadership": [
            "leadership", "leading", "organizing",
            "team management"
        ]
    }

    GOAL_PATTERNS = [
        r"\bi want to\s+(.+)",
        r"\bi hope to\s+(.+)",
        r"\bi plan to\s+(.+)",
        r"\bmy goal is to\s+(.+)",
        r"\bi would like to\s+(.+)"
    ]


    def is_negative_statement(self, text, keyword):

        negative_patterns = [
            r"\b(?:do not|don't|dont|never)\s+(?:really\s+)?(?:like|enjoy|love|prefer|want)\b",
            r"\b(?:dislike|hate|avoid)\b",
            r"\bnot\s+(?:really\s+)?interested\s+in\b",
            r"\bno\s+interest\s+in\b"
        ]

        keyword_pattern = r"\b" + re.escape(keyword) + r"\b"

        for match in re.finditer(keyword_pattern, text):

            prefix = text[:match.start()]

            prefix = re.split(
                r"\b(?:but|however|although|yet)\b|,",
                prefix
            )[-1]

            if not any(
                re.search(pattern, prefix)
                for pattern in negative_patterns
            ):
                return False

        return True

    def extract(self, history):

        interests = {}
        goals = []
        user_messages = []

        for item in history:

            if item.get("role") != "user":
                continue

            content = item.get("content", "").strip()

            if not content:
                continue

            user_messages.append(content)

            for sentence in re.split(r"[.!?;]+", content):

                sentence = sentence.strip()
                text = sentence.lower()

                if not text:
                    continue

                for category, keywords in self.INTERESTS.items():

                    for keyword in keywords:

                        pattern = (
                            r"\b" + re.escape(keyword) + r"\b"
                        )

                        if re.search(pattern, text) and not self.is_negative_statement(text, keyword):

                            evidence = interests.setdefault(
                                category, []
                            )

                            if sentence not in evidence:
                                evidence.append(sentence)

                for pattern in self.GOAL_PATTERNS:

                    match = re.search(
                        pattern, sentence, re.IGNORECASE
                    )

                    if match:

                        goal = match.group(1).strip()

                        if goal and goal not in goals:
                            goals.append(goal)

        return {
            "interest_signals": list(interests.keys()),
            "interest_evidence": interests,
            "stated_goals": goals,
            "possible_connections": self.find_connections(
                interests
            ),
            "user_message_count": len(user_messages),
            "assessment_type": "exploratory",
            "extraction_method": "rule_based"
        }

    def find_connections(self, interests):

        categories = set(interests)
        connections = []

        combinations = [
            (
                {"creativity", "technology"},
                "Creative technology and digital design"
            ),
            (
                {"technology", "helping_others"},
                "Technology for social impact"
            ),
            (
                {"creativity", "entrepreneurship"},
                "Creative entrepreneurship"
            ),
            (
                {"technology", "entrepreneurship"},
                "Technology-based entrepreneurship"
            ),
            (
                {"research", "problem_solving"},
                "Research and analytical exploration"
            ),
            (
                {"communication", "leadership"},
                "Team leadership and communication"
            )
        ]

        for required, connection in combinations:

            if required.issubset(categories):
                connections.append(connection)

        return connections
