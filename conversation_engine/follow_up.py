class FollowUpGenerator:

    INTEREST_QUESTIONS = {
        "creativity": [
            "What kind of creative activities make you lose track of time?",
            "Have you ever created something you felt particularly proud of?"
        ],
        "technology": [
            "What kinds of problems would you enjoy solving using technology?",
            "Is there a technology you have always wanted to explore?"
        ],
        "helping_others": [
            "Can you describe a time when helping someone felt rewarding?",
            "What kinds of people or communities would you enjoy supporting?"
        ],
        "entrepreneurship": [
            "What everyday problem would you like to solve through a business?",
            "What kind of business would you enjoy building?"
        ],
        "research": [
            "What topics make you naturally curious?",
            "What unanswered question would you enjoy investigating?"
        ],
        "problem_solving": [
            "What type of challenging problem do you enjoy solving?",
            "Can you describe a problem you solved in an unexpected way?"
        ],
        "communication": [
            "What topics do you enjoy explaining to others?",
            "When do you feel most comfortable expressing your ideas?"
        ],
        "leadership": [
            "What do you enjoy about working with a team?",
            "Can you describe a time when you took initiative?"
        ]
    }

    CONNECTION_QUESTIONS = {
        "Creative technology and digital design":
            "What would you enjoy creating by combining design and technology?",
        "Technology for social impact":
            "How would you use technology to help other people?",
        "Creative entrepreneurship":
            "Could you imagine turning a creative interest into a business?",
        "Technology-based entrepreneurship":
            "What technology-based solution would you enjoy building?",
        "Research and analytical exploration":
            "What real-world problem would you enjoy researching and solving?",
        "Team leadership and communication":
            "How would you use your communication interests to support a team?"
    }

    GENERAL_QUESTIONS = [
        "What activities make you feel curious or excited?",
        "What is something you enjoy doing outside your usual responsibilities?",
        "What is something you have always wanted to learn?",
        "What experience has made you feel particularly proud?",
        "What possibility would you like to explore next?"
    ]

    def generate(self, profile, history=None):

        history = history or []

        previous_replies = " ".join(
            item.get("content", "").lower()
            for item in history
            if item.get("role") == "assistant"
        )

        candidates = []

        for goal in profile.get("stated_goals", []):

            candidates.append(
                "You mentioned a personal goal. "
                f"What motivates you to pursue this goal: {goal}?"
            )

        for connection in profile.get(
            "possible_connections", []
        ):

            question = self.CONNECTION_QUESTIONS.get(
                connection
            )

            if question:
                candidates.append(question)

        for interest in profile.get("interest_signals", []):

            candidates.extend(
                self.INTEREST_QUESTIONS.get(interest, [])
            )

        candidates.extend(self.GENERAL_QUESTIONS)

        for question in candidates:

            if question.lower() not in previous_replies:
                return question

        return (
            "We have explored several possibilities. "
            "Which one would you like to investigate further?"
        )
