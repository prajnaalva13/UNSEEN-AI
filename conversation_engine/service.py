from .engine import ConversationEngine
from .profile import UserProfileExtractor


class ConversationService:

    def __init__(self, mode="mock", max_messages=20):

        if mode not in ("mock", "gemini"):
            raise ValueError("Invalid conversation mode")

        self.mode = mode
        self.max_messages = max_messages

    def chat(self, message, history=None):

        try:
            engine = ConversationEngine(
                mode=self.mode,
                max_messages=self.max_messages
            )

            if history is not None:
                engine.restore_history(history)

            reply = engine.respond(message)

            return {
                "success": True,
                "mode": self.mode,
                "reply": reply,
                "history": engine.get_history(),
                "profile": engine.get_profile(),
                "error": None
            }

        except ValueError as error:

            return {
                "success": False,
                "mode": self.mode,
                "reply": None,
                "history": None,
                "profile": None,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": str(error)
                }
            }

        except RuntimeError:

            return {
                "success": False,
                "mode": self.mode,
                "reply": None,
                "history": None,
                "profile": None,
                "error": {
                    "code": "AI_SERVICE_ERROR",
                    "message": (
                        "The AI service could not generate "
                        "a response. Please try again."
                    )
                }
            }

    def get_discovery_profile(self, history):

        engine = ConversationEngine(
            mode="mock",
            max_messages=self.max_messages
        )

        engine.restore_history(history)

        return engine.get_profile()

    def new_conversation(self):

        return {
            "success": True,
            "mode": self.mode,
            "history": [],
            "profile": UserProfileExtractor().extract([])
        }
