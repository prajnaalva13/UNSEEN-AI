# UNSEEN AI - Member 2 Final Contribution

## Role
Discovery and Recommendation Engine Developer

## Features
- Knowledge base containing 100 opportunities
- Member 1 profile integration
- Multi-turn interest extraction
- Basic negative preference detection
- Goal-aware weighted recommendations
- Cross-interest opportunity discovery
- Evidence-linked exploratory strengths
- Three-phase action roadmaps
- JSON-compatible integration interface

## Architecture

Member 1 ConversationService
    -> User profile and conversation history
    -> Discovery Engine
    -> Knowledge Base
    -> Weighted Recommendation Engine
    -> Member 3 Web Application

## Files

- backend/discovery.py
- backend/recommendations.py
- data/knowledge.json
- tests/test_discovery.py
- tests/member2/test_integration.py

## Matching Algorithm

Score = 3 x matched interests
      + 2 x matched goal tags
      + 2 cross-interest bonus when at least two tags match
      + 5 x directly expressed interest matches

Scores are ranking values, not probabilities.

## Installation

python -m pip install -r requirements-conversation.txt

## Manual Testing

python -m backend.recommendations

## Automated Testing

python -m pytest tests -v

## Member 3 Integration

    from conversation_engine import ConversationService
    from backend.recommendations import discover_from_chat_result

    service = ConversationService(mode="mock")
    result = service.chat(
        "I enjoy coding and drawing.",
        history=[]
    )

    if result["success"]:
        result["discovery"] = discover_from_chat_result(result)

Use Gemini mode when the private API key is configured.

The discovery result contains interests, goals, evidence,
potential strengths, opportunities, scores, explanations,
action steps, roadmaps and follow-up questions.

## Responsible AI

Recommendations are exploratory suggestions.
Potential strengths are not verified personal abilities.
Never expose API credentials.
Do not send personal conversations to external services
without appropriate consent.

## Limitations

- Keyword-based extraction may misinterpret complex language.
- Knowledge base is curated and limited to 100 opportunities.
- Recommendations are not live job listings.
- Roadmaps are general starting points.
- Budget and time constraints are not automatically enforced.
- Gemini conversation generation is handled by Member 1.
- Full frontend integration remains Member 3's responsibility.

## Branch

feature/discovery-engine
