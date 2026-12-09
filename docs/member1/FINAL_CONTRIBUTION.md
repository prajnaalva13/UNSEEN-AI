# UNSEEN AI - Member 1 Final Contribution

## Role
Member 1 - AI Conversation Developer

## Project Tagline
Discover possibilities you never knew existed.

## Contribution Overview
Developed a personalised, context-aware AI conversation
engine powered by Google Gemini.

## Technologies
- Python 3.11.5
- Gemini 3.5 Flash-Lite
- Google GenAI 3.8.0
- Python-dotenv 1.2.4
- Pytest 9.2.0
- Git and GitHub

## Completed Features
- Live Gemini conversation generation
- Rule-based mock conversation mode
- Multi-turn contextual conversations
- Conversation history management and restoration
- Independent user sessions
- User interest and goal extraction
- Evidence-based exploratory profiles
- Negative preference detection
- Cross-interest discovery
- Personalised follow-up questions
- Enhanced AI system prompt
- Structured Gemini personalisation
- Input validation
- API retry and failure handling
- Conversation history protection
- Team integration interfaces

## Module Architecture
- engine.py: Main conversation engine
- context.py: Conversation context management
- prompts.py: AI system instructions
- profile.py: Structured user profile extraction
- follow_up.py: Personalised question generation
- service.py: Team integration interfaces
- __init__.py: Public package exports
- .env.example: Safe configuration template

## Installation

    python -m pip install -r requirements-conversation.txt

## Configuration
Copy conversation_engine/.env.example to the project root
as .env only if a configured .env does not already exist.

Configure GEMINI_API_KEY with a valid private API key.
Set GEMINI_MODEL to gemini-3.5-flash-lite.

Never commit actual API credentials.

## Member 2 Integration

    from conversation_engine import ConversationService

    service = ConversationService(mode="mock")
    result = service.chat("I enjoy coding.")
    profile = service.get_discovery_profile(result["history"])

The profile contains interests, supporting evidence,
stated goals and possible connections.

Treat extracted signals as exploratory information,
not verified personal abilities.

## Member 3 Integration

    from conversation_engine import ConversationService

    service = ConversationService(mode="gemini")
    result = service.chat("I enjoy coding.", history=[])

    if result["success"]:
        print(result["reply"])
        history = result["history"]
        profile = result["profile"]
    else:
        print(result["error"]["message"])

Pass previous successful history for subsequent messages.
Do not overwrite stored history after failed requests.

The web application is responsible for persistent storage,
session ownership, authentication and user consent.

## Testing

    python -m pytest tests/member1 -v

Verified results:
- Conversation regression tests: 28 passed
- Gemini API and failure tests: 16 passed
- Total automated tests: 44 passed
- Failed tests: 0
- Execution time: 0.90 seconds
- Live Gemini responses: 3 successful
- Dependency conflicts: 0

Automated API tests use simulated responses.

## Privacy and Responsible AI
- Never expose API credentials.
- Obtain appropriate consent before sending personal
  conversations to an external AI provider.
- Avoid unsupported personal assessments.
- Respect user preferences and boundaries.
- Treat discovered strengths as possibilities.
- Prompt instructions are not a complete security guarantee.

## Known Limitations
- Profile extraction is rule-based.
- Complex language may be misclassified.
- Default context is limited to 20 messages.
- Gemini availability depends on the external provider.
- Mock responses are less flexible than live AI responses.
- Unexpected network exceptions and whitespace-only
  responses require additional testing.
- Full integration with Members 2 and 3 remains pending.

## Contribution Outcome
Successfully developed and locally validated a modular
AI conversation engine supporting intelligent conversations,
personalised responses, exploratory user profiles,
cross-interest discovery and team integration interfaces.

## GitHub Branch
feature/conversation-engine
