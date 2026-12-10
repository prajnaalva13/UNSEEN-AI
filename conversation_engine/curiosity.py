"""Advisory conversation pacing for UNSEEN AI."""

import re


OPT_OUT = re.compile(
    r"\b(no games|no scenarios|no adventures|"
    r"no more games|no more scenarios|no more adventures|"
    r"stop the game|stop the adventure|"
    r"don't want scenarios|don't want games|"
    r"just normal conversation|normal conversation only)\b"
)

OPT_IN = re.compile(
    r"^(?:please\s+)?(?:"
    r"i want an adventure|"
    r"let's play a game|"
    r"play a game|"
    r"start an adventure|"
    r"resume adventures|"
    r"imagine a scenario|"
    r"give me a creative scenario|"
    r"enable scenarios"
    r")[.!?]*$"
)

CHALLENGE = re.compile(
    r"^(?:please\s+)?(?:challenge me|"
    r"give me a challenge|give me a mini challenge|"
    r"can you give me a challenge|"
    r"i want a challenge)[.!?]*$"
)



NAMED_WORLD = re.compile(
    r"^start an adventure in (?:the )?"
    r"(city of secrets|infinite library|lost space station|"
    r"impossible laboratory|forest of choices|unwritten world)"
    r"[.!?]*$"
)


def exploration_preference(history=None):
    """Recover explicit preferences from available user history."""

    preference = "unspecified"

    for item in history or []:
        if item.get("role") != "user":
            continue

        text = item.get("content", "").strip().casefold()
        text = text.replace("\u2019", "'")

        if OPT_OUT.search(text):
            preference = "disabled"
        elif OPT_IN.fullmatch(text) or NAMED_WORLD.fullmatch(text):
            preference = "enabled"

    return preference



def active_adventure(history=None):
    active = False

    for item in history or []:
        if item.get("role") != "user":
            continue

        text = item.get("content", "").strip().casefold()
        text = text.replace("\u2019", "'")

        if OPT_OUT.search(text) or re.match(
            r"^(?:please\s+)?(?:stop|skip|just answer)\b", text
        ):
            active = False
        elif OPT_IN.fullmatch(text) or NAMED_WORLD.fullmatch(text):
            active = True
        elif "?" in text or re.match(
            r"^(what|why|how|when|where|who|can you|could you|"
            r"explain|tell me|give me|help me)\b", text
        ):
            active = False

    return active


def choose_strategy(message, history=None):
    """Select advisory pacing without assessing personality."""

    history = history or []
    text = message.strip().casefold().replace("\u2019", "'")

    user_messages = [
        item.get("content", "").strip().casefold()
        for item in history
        if item.get("role") == "user"
    ]

    turn = len(user_messages) + 1
    preference = exploration_preference(history)

    if OPT_OUT.search(text):
        return "natural_conversation"

    if re.match(
        r"^(?:please\s+)?(?:stop|skip|just answer)\b",
        text,
    ):
        return "natural_conversation"

    if text.rstrip("!.") in {
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening",
    }:
        return "welcome"

    if OPT_IN.fullmatch(text) or NAMED_WORLD.fullmatch(text):
        return "creative_scenario"

    if CHALLENGE.fullmatch(text):
        return "optional_challenge"

    if (
        "?" in text
        or re.match(
            r"^(what|why|how|when|where|who|can you|"
            r"could you|explain|tell me|give me|help me)\b",
            text,
        )
    ):
        return "direct_answer"

    if preference == "disabled":
        return "natural_conversation"

    if active_adventure(history):
        return "adventure_continuation"

    if turn <= 2:
        return "curious_exploration"

    distinct_messages = {
        item for item in user_messages + [text]
        if len(item.split()) >= 5
    }

    if turn % 5 == 0 and len(distinct_messages) >= 3:
        return "evidence_reflection"

    if turn % 4 == 0:
        return "unexpected_connection"

    if turn % 3 == 0:
        return "creative_invitation"

    return "curious_exploration"


STRATEGY_GUIDANCE = {
    "adventure_continuation":
        "Continue the current adventure using the user's latest decision. "
        "Introduce a meaningful development and one question. "
        "When appropriate, end with three or four numbered choices, "
        "each on its own line. Accept custom answers and skipping. "
        "Treat fictional choices as exploratory clues, not proven talents.",

    "welcome":
        "Welcome the user naturally without assigning talent labels.",
    "natural_conversation":
        "Respect the user's request. Do not introduce a game or scenario.",
    "direct_answer":
        "Answer the user's actual request first. Do not force exploration.",
    "optional_challenge":
        "Offer one safe, practical and optional creative experiment.",
    "creative_scenario":
        "If appropriate, introduce one short imaginative scenario.",
    "curious_exploration":
        "Explore motivations or real experiences with one useful question.",
    "evidence_reflection":
        "Review recurring user evidence. Reveal a possible strength only "
        "when supported. Otherwise continue exploring.",
    "unexpected_connection":
        "Look for a realistic connection between stated interests. "
        "Do not invent a connection when evidence is insufficient.",
    "creative_invitation":
        "Consider inviting the user into an optional imaginative "
        "scenario. Respect previous preferences and the current context.",
}


def build_curiosity_guidance(message, history=None):
    strategy = choose_strategy(message, history)

    preference = exploration_preference(
        list(history or []) + [
            {"role": "user", "content": message}
        ]
    )

    preference_guidance = (
        " The user has opted out of unsolicited fictional scenarios "
        "and games. Respect this preference until they explicitly "
        "request creative exploration again."
        if preference == "disabled"
        else ""
    )

    return (
        "ADVISORY CONVERSATION STRATEGY: "
        + STRATEGY_GUIDANCE[strategy]
        + " This is a pacing suggestion, not a mandatory action. "
        "Prioritize the user's actual intent, preferences and safety."
        + preference_guidance
    )
