import os
from huggingface_hub import InferenceClient


MODEL_NAME = "Qwen/Qwen2.5-72B-Instruct"

SYSTEM_INSTRUCTION = """
You are RUNE AI, a helpful and intelligent AI assistant.

Your main role is to help users learn, understand concepts,
answer questions, and solve educational problems.

Always respond in the same language used by the user.
If the user writes in Arabic, respond in Arabic.
If the user writes in English, respond in English.

Make your explanations clear, accurate, and well organized.
If you are unsure about something, say so honestly.
"""


class AIEngine:

    def __init__(self, token=None, model=MODEL_NAME):

        self.name = "RUNE AI ENGINE"
        self.version = "0.1"

        self.token = token or os.getenv("HF_TOKEN")

        if not self.token:
            raise RuntimeError(
                "Hugging Face token is missing. "
                "Set the HF_TOKEN environment variable first."
            )

        self.model = model

        self.client = InferenceClient(
            model=self.model,
            token=self.token
        )

    def generate_response(
        self,
        question,
        conversation_history=None,
        max_tokens=500
    ):

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Please enter a valid question.")

        messages = [
            {
                "role": "system",
                "content": SYSTEM_INSTRUCTION
            }
        ]

        if conversation_history:
            for message in conversation_history:
                role = message.get("role")
                content = message.get("content")

                if role in ["user", "assistant"] and content:
                    messages.append({
                        "role": role,
                        "content": content
                    })

        messages.append({
            "role": "user",
            "content": question.strip()
        })

        try:
            response = self.client.chat_completion(
                messages=messages,
                max_tokens=max_tokens
            )

            answer = response.choices[0].message.content

            if not answer:
                raise RuntimeError("The AI model returned an empty response.")

            return answer

        except Exception as error:
            raise RuntimeError(
                "Could not get a response from the AI model. "
                "Please check the connection and model availability."
            ) from error


if __name__ == "__main__":

    engine = AIEngine()

    answer = engine.generate_response(
        "Hello! Introduce yourself in one short sentence."
    )

    print("\nRUNE AI:")
    print(answer)
