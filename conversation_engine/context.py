class ConversationContext:

    def __init__(self, max_messages=20):
        if max_messages < 2 or max_messages % 2 != 0:
            raise ValueError(
                "max_messages must be a positive even number"
            )

        self.max_messages = max_messages
        self.messages = []

    def add_exchange(self, user_message, ai_response):
        if not isinstance(user_message, str):
            raise ValueError("User message must be text")

        if not isinstance(ai_response, str):
            raise ValueError("AI response must be text")

        if not user_message.strip() or not ai_response.strip():
            raise ValueError("Messages cannot be empty")

        self.messages.extend([
            {
                "role": "user",
                "content": user_message.strip()
            },
            {
                "role": "assistant",
                "content": ai_response.strip()
            }
        ])

        self.messages = self.messages[-self.max_messages:]

    def get_history(self):
        return [message.copy() for message in self.messages]

    def get_recent_messages(self, limit=6):
        if limit <= 0:
            return []

        return [
            message.copy()
            for message in self.messages[-limit:]
        ]

    def restore(self, history):
        if not isinstance(history, list):
            raise ValueError("History must be a list")

        if len(history) % 2 != 0:
            raise ValueError("Incomplete conversation exchange")

        restored = []

        for index, message in enumerate(history):
            expected_role = (
                "user" if index % 2 == 0 else "assistant"
            )

            if not isinstance(message, dict):
                raise ValueError("Invalid history entry")

            if message.get("role") != expected_role:
                raise ValueError("Invalid conversation role")

            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise ValueError("Invalid message content")

            restored.append({
                "role": expected_role,
                "content": content.strip()
            })

        self.messages = restored[-self.max_messages:]

    def clear(self):
        self.messages.clear()

    def count(self):
        return len(self.messages)
