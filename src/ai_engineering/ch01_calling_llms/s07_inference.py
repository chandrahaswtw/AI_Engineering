import os
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

# openAI Python SDK specifically looks for OPENAI_API_KEY env variable.


def inference():

    client = OpenAI()
    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "user",
            "content": "You toss 2 coins. One of them is heads. What's the probability the other is tails? Answer with the probability only.",
        }
    ]

    response = client.chat.completions.create(
        model="gpt-6-luna", messages=messages, reasoning_effort="low"
    )

    content = response.choices[0].message.content
    return content or ""
