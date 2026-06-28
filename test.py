from anthropic import Anthropic

from config import (
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL
)

client = Anthropic(
    api_key=ANTHROPIC_API_KEY
)

print(f"\nModel: {ANTHROPIC_MODEL}")

response = client.messages.create(
    model=ANTHROPIC_MODEL,
    max_tokens=100,
    messages=[
        {
            "role": "user",
            "content": "Say hello and tell me you are working."
        }
    ]
)

print("\nResponse:\n")
print(response.content[0].text)