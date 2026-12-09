# UNSEEN AI - Integration Contracts

Version: 1.0 (Proposed)

## Member 1 - Conversation Engine

Proposed module: conversation_engine
Proposed function: generate_response

Input:
{
    "message": "I enjoy drawing and helping people.",
    "history": [],
    "user_profile": {}
}

Output:
{
    "reply": "What kind of things do you enjoy drawing?",
    "follow_up_questions": [],
    "extracted_interests": [],
    "extracted_strengths": [],
    "discovery_ready": false
}

## Member 2 - Discovery Engine

Proposed module: discovery_engine
Proposed function: discover_opportunities

Input:
{
    "history": [],
    "interests": [],
    "strengths": [],
    "user_profile": {}
}

Output:
{
    "hidden_strengths": [],
    "interests": [],
    "opportunities": [
        {
            "title": "UI/UX Design",
            "category": "career",
            "description": "Explore digital product design.",
            "reason": "Connects creativity with helping people.",
            "action_steps": []
        }
    ],
    "unexpected_connections": [],
    "action_roadmap": []
}

Recommendations must be exploratory suggestions,
not definitive assessments of talent.

## Member 3 - Web Application

Responsibilities:
- Frontend interface
- Flask REST API
- SQLite conversation storage
- Integration adapters
- Input validation
- Error handling
- Testing and deployment

## Proposed API Endpoints

GET /api/health
POST /api/chat
POST /api/discover
GET /api/conversations
POST /api/conversations
GET /api/conversations/<id>
DELETE /api/conversations/<id>
GET /api/discoveries/<conversation_id>

## Standard Success Response

{
    "success": true,
    "data": {},
    "error": null
}

## Standard Error Response

{
    "success": false,
    "data": null,
    "error": {
        "code": "INVALID_INPUT",
        "message": "A valid message is required."
    }
}

## Integration Rules

1. Modules exchange JSON-compatible dictionaries.
2. API keys must never be exposed to the frontend.
3. Each module must handle invalid input.
4. Mock mode must be clearly distinguished from live AI.
5. Conversation history must remain session-specific.
6. Recommendations must include supporting reasons.
7. Users must be able to delete conversation history.
8. Final function names must be agreed by all members.
