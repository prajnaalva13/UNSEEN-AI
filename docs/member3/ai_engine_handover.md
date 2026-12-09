# AI Engine Integration Handover

## Integration Architecture

Frontend
    -> Flask API
    -> Input validation
    -> Integration service
    -> AI engine
    -> Output validation
    -> SQLite persistence
    -> Frontend rendering

## Member 1 - Conversation Engine

Proposed callable:

generate_response(payload)

Input dictionary:

- message: Current user message.
- history: Previous user and assistant messages.
- user_profile: Optional profile dictionary.

History entries contain role and content.

Required output dictionary:

- reply: Non-empty response string.
- follow_up_questions: List of strings.
- extracted_interests: List of strings.
- extracted_strengths: List of strings.
- discovery_ready: Boolean.

Conversation requirements:

- Ask clear and meaningful questions.
- Prefer one manageable question at a time.
- Provide examples when users are uncertain.
- Avoid repetitive questions.
- Adapt questions to previous answers.
- Avoid presenting inferred strengths as verified facts.

## Member 2 - Discovery Engine

Proposed callable:

discover_opportunities(payload)

Input dictionary:

- history: Conversation messages.
- interests: List of strings.
- strengths: List of strings.
- user_profile: Optional profile dictionary.

Required output dictionary:

- is_personalized: Boolean.
- hidden_strengths: List of dictionaries.
- interests: List of strings.
- opportunities: List of dictionaries.
- unexpected_connections: List of dictionaries.
- action_roadmap: List of dictionaries.

Hidden strength fields:

- title
- description
- evidence

Opportunity fields:

- title
- category
- description
- reason
- action_steps

Supported opportunity categories:

- career
- project
- learning
- business

Unexpected connection fields:

- title
- interests
- description
- reason
- first_step

Roadmap stage fields:

- id
- stage
- title
- duration
- description
- tasks

Each roadmap stage requires a unique identifier.

Personalized live results must set is_personalized
to true and must not identify themselves as mock.

## Flask Integration Configuration

The current application supports callable injection:

- CONVERSATION_ENGINE_CALLABLE
- DISCOVERY_ENGINE_CALLABLE

Example configuration after importing the actual
teammate functions:

    application = create_app({
        "APP_MODE": "live",
        "CONVERSATION_ENGINE_CALLABLE": generate_response,
        "DISCOVERY_ENGINE_CALLABLE": discover_opportunities
    })

This is an integration example, not a standalone
working startup script.

Actual import paths and environment-based startup
configuration must be finalized after receiving
the teammate implementations.

## API Endpoints

- POST /api/chat
- GET /api/discoveries/{conversation_id}
- POST /api/discoveries/{conversation_id}/generate
- POST /api/discoveries/{conversation_id}/preview
- PATCH /api/discoveries/{conversation_id}/progress
- POST /api/discoveries/{conversation_id}/progress/reset

## Security Requirements

- Keep Gemini API keys in environment variables.
- Never commit .env or database files.
- Do not expose provider exceptions to users.
- Validate all engine outputs.
- Preserve conversation ownership checks.
- Avoid holding database write locks during AI calls.
- Inform users about external AI processing.

## Handover Checklist

- [ ] Member 1 shares module path and callable.
- [ ] Member 2 shares module path and callable.
- [ ] Confirm agreed input and output contracts.
- [ ] Verify engine dependencies.
- [ ] Configure Gemini securely.
- [ ] Test actual conversation generation.
- [ ] Test actual personalized discovery generation.
- [ ] Verify browser workflow.
- [ ] Complete final integration approval.

The contracts remain proposed until confirmed
against the actual teammate implementations.
